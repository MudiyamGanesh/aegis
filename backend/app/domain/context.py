import os
import re
from enum import Enum
from typing import List, Optional, Dict, Any
from urllib.parse import urlparse, urlunparse
from dataclasses import dataclass, field
from pydantic import BaseModel, Field


class ContextType(str, Enum):
    """
    Conceptual context types supported in Aegis.
    Represents the bundle or target environment associated with an application.
    """
    FILE_FOLDER = "file_folder"
    VAULT = "vault"
    VIRTUAL_MACHINE = "virtual_machine"
    WEBSITE = "website"
    BROWSER_WEBSITE = "browser_website"
    BROWSER_PROFILE_WEBSITE = "browser_profile_website"
    BROWSER_PROFILE_GROUP = "browser_profile_group"
    DOCUMENTS = "documents"

    # Convenient aliases/subtypes
    FILE = "file"
    FOLDER = "folder"
    URL = "url"

    @classmethod
    def _missing_(cls, value: object):
        if isinstance(value, str):
            val_norm = value.lower().replace("-", "_").replace(" ", "_")
            for member in cls:
                if member.value == val_norm or member.name.lower() == val_norm:
                    return member
        return None


def canonicalize_windows_path(path: str, is_folder: Optional[bool] = None) -> str:
    """
    Canonicalizes a Windows file or folder path.
    - Strips surrounding quotes and whitespace.
    - Normalizes slashes to backslashes.
    - Resolves relative dots (.) and parent directories (..).
    - Lowercases drive letter and path for Windows case-insensitivity.
    - Strips trailing backslash (unless it's a drive root like C:\\).
    """
    if not path:
        return ""

    clean = path.strip().strip('"').strip("'")
    if not clean:
        return ""

    # Normalize slashes and relative references
    norm = os.path.normpath(clean)

    # Windows is case-insensitive: normalize casing
    norm = os.path.normcase(norm)

    # Strip trailing backslash unless drive root e.g. "c:\"
    drive, rest = os.path.splitdrive(norm)
    if rest != "\\" and norm.endswith("\\"):
        norm = norm.rstrip("\\")

    return norm


def is_path_folder(path: str, is_folder: Optional[bool] = None) -> bool:
    """
    Determines whether a canonical path represents a folder or a file.
    Respects explicit hint if provided; otherwise inspects the filesystem or path structure.
    """
    if is_folder is not None:
        return is_folder

    clean = path.strip().strip('"').strip("'")
    if clean.endswith("/") or clean.endswith("\\"):
        return True

    if os.path.exists(clean):
        return os.path.isdir(clean)

    # If not existing on disk and has no extension, default to False (file) unless specified
    _, ext = os.path.splitext(clean)
    if not ext:
        # Ambiguous non-existent path without extension
        return False
    return False


def canonicalize_url(url: str) -> str:
    """
    Canonicalizes a Web URL.
    - Lowercases scheme and hostname.
    - Removes standard default ports (80 for http, 443 for https).
    - Normalizes path (strips redundant slashes, strips trailing slash on root domain).
    """
    if not url:
        return ""

    raw = url.strip()
    if not re.match(r"^https?://", raw, re.IGNORECASE):
        raw = f"https://{raw}"

    parsed = urlparse(raw)
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()

    # Strip default ports
    if scheme == "http" and netloc.endswith(":80"):
        netloc = netloc[:-3]
    elif scheme == "https" and netloc.endswith(":443"):
        netloc = netloc[:-4]

    path = parsed.path
    if path == "/":
        path = ""
    elif path.endswith("/") and len(path) > 1:
        path = path.rstrip("/")

    return urlunparse((scheme, netloc, path, parsed.params, parsed.query, parsed.fragment))


def canonicalize_documents(documents: List[str]) -> List[str]:
    """
    Canonicalizes and sorts a collection of document paths for stable identity.
    """
    seen = set()
    result = []
    for doc in documents:
        if not doc:
            continue
        canon = canonicalize_windows_path(doc, is_folder=False)
        if canon and canon not in seen:
            seen.add(canon)
            result.append(canon)
    result.sort()
    return result


@dataclass(frozen=True)
class ContextIdentity:
    """
    Immutable representation of a stable Context identity.
    Guarantees:
    - Equivalent representations of the same target resolve to the exact same identity.
    - Different targets never collapse into one identity.
    """
    context_type: ContextType
    canonical_id: str
    target: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return self.canonical_id

    def __eq__(self, other: object) -> bool:
        if isinstance(other, ContextIdentity):
            return self.canonical_id == other.canonical_id
        if isinstance(other, str):
            return self.canonical_id == other
        return False

    def __hash__(self) -> int:
        return hash(self.canonical_id)


def resolve_context_identity(context: "Context") -> ContextIdentity:
    """
    Resolves a configured Context bundle into a stable, canonical ContextIdentity.
    Distinguishes files, folders, URLs, vaults, VMs, documents, browser profiles, and groups.
    """
    ctype = context.context_type

    # 1. FILE / FOLDER
    if ctype in (ContextType.FILE_FOLDER, ContextType.FILE, ContextType.FOLDER):
        target_path = context.path or ""
        canon_path = canonicalize_windows_path(target_path, is_folder=context.is_folder)
        is_dir = False
        if ctype == ContextType.FOLDER:
            is_dir = True
        elif ctype == ContextType.FILE:
            is_dir = False
        else:
            is_dir = is_path_folder(target_path, context.is_folder)

        prefix = "folder" if is_dir else "file"
        canonical_id = f"{prefix}:{canon_path}"
        return ContextIdentity(
            context_type=ContextType.FOLDER if is_dir else ContextType.FILE,
            canonical_id=canonical_id,
            target=canon_path,
            extra={"is_folder": is_dir}
        )

    # 2. VAULT
    elif ctype == ContextType.VAULT:
        # Prefer canonical filesystem path when a vault path is available
        if context.path:
            canon_vault = canonicalize_windows_path(context.path, is_folder=True)
            canonical_id = f"vault:{canon_vault}"
            return ContextIdentity(
                context_type=ContextType.VAULT,
                canonical_id=canonical_id,
                target=canon_vault,
                extra={"vault_name": context.vault_name} if context.vault_name else {}
            )
        else:
            # Use vault name only when no path-based identity is available
            canon_vault = (context.vault_name or "").strip().lower()
            canonical_id = f"vault:{canon_vault}"
            return ContextIdentity(
                context_type=ContextType.VAULT,
                canonical_id=canonical_id,
                target=canon_vault
            )

    # 3. VIRTUAL MACHINE
    elif ctype == ContextType.VIRTUAL_MACHINE:
        vm_name = (context.vm_name or context.path or "").strip().lower()
        canonical_id = f"vm:{vm_name}"
        return ContextIdentity(
            context_type=ContextType.VIRTUAL_MACHINE,
            canonical_id=canonical_id,
            target=vm_name
        )

    # 4. WEBSITE
    elif ctype in (ContextType.WEBSITE, ContextType.URL):
        target_url = context.url or context.path or ""
        canon_url = canonicalize_url(target_url)
        canonical_id = f"website:{canon_url}"
        return ContextIdentity(
            context_type=ContextType.WEBSITE,
            canonical_id=canonical_id,
            target=canon_url
        )

    # 5. BROWSER + WEBSITE
    elif ctype == ContextType.BROWSER_WEBSITE:
        browser = (context.browser or "default").strip().lower()
        canon_url = canonicalize_url(context.url or context.path or "")
        canonical_id = f"browser_website:{browser}|{canon_url}"
        return ContextIdentity(
            context_type=ContextType.BROWSER_WEBSITE,
            canonical_id=canonical_id,
            target=canon_url,
            extra={"browser": browser}
        )

    # 6. BROWSER + PROFILE + WEBSITE
    elif ctype == ContextType.BROWSER_PROFILE_WEBSITE:
        browser = (context.browser or "default").strip().lower()
        profile = (context.profile or "default").strip().lower()
        canon_url = canonicalize_url(context.url or context.path or "")
        canonical_id = f"browser_profile_website:{browser}|{profile}|{canon_url}"
        return ContextIdentity(
            context_type=ContextType.BROWSER_PROFILE_WEBSITE,
            canonical_id=canonical_id,
            target=canon_url,
            extra={"browser": browser, "profile": profile}
        )

    # 7. BROWSER + PROFILE + GROUP
    elif ctype == ContextType.BROWSER_PROFILE_GROUP:
        browser = (context.browser or "default").strip().lower()
        profile = (context.profile or "default").strip().lower()
        group = (context.group or "default").strip().lower()
        canonical_id = f"browser_profile_group:{browser}|{profile}|{group}"
        return ContextIdentity(
            context_type=ContextType.BROWSER_PROFILE_GROUP,
            canonical_id=canonical_id,
            target=group,
            extra={"browser": browser, "profile": profile, "group": group}
        )

    # 8. DOCUMENT(S)
    elif ctype == ContextType.DOCUMENTS:
        doc_list = context.documents or ([context.path] if context.path else [])
        canon_docs = canonicalize_documents(doc_list)
        canonical_id = f"documents:{';'.join(canon_docs)}"
        return ContextIdentity(
            context_type=ContextType.DOCUMENTS,
            canonical_id=canonical_id,
            target=";".join(canon_docs),
            extra={"documents": canon_docs}
        )

    else:
        raise ValueError(f"Unsupported context type: {ctype}")


class Context(BaseModel):
    """
    Domain model representing the configured Context bundle associated with an application.
    Replaces the project-centric model with a generic, extensible structure.
    """
    id: Optional[str] = None
    context_type: ContextType
    path: Optional[str] = None
    url: Optional[str] = None
    vm_name: Optional[str] = None
    vault_name: Optional[str] = None
    browser: Optional[str] = None
    profile: Optional[str] = None
    group: Optional[str] = None
    documents: List[str] = Field(default_factory=list)
    is_folder: Optional[bool] = None
    extra: Dict[str, Any] = Field(default_factory=dict)

    @property
    def identity(self) -> ContextIdentity:
        """Computes and returns the stable ContextIdentity."""
        return resolve_context_identity(self)

    @property
    def canonical_id(self) -> str:
        """Returns the stable string identity for this Context."""
        return self.identity.canonical_id

    @classmethod
    def from_path(cls, path: str, is_folder: Optional[bool] = None, **kwargs) -> "Context":
        """Creates a FILE_FOLDER Context from a filesystem path."""
        folder = is_path_folder(path, is_folder)
        ctype = ContextType.FOLDER if folder else ContextType.FILE
        return cls(
            context_type=ctype,
            path=path,
            is_folder=folder,
            **kwargs
        )

    @classmethod
    def from_vault(cls, vault_name: str, path: Optional[str] = None, **kwargs) -> "Context":
        """Creates a VAULT Context."""
        return cls(
            context_type=ContextType.VAULT,
            vault_name=vault_name,
            path=path,
            **kwargs
        )

    @classmethod
    def from_vm(cls, vm_name: str, **kwargs) -> "Context":
        """Creates a VIRTUAL_MACHINE Context."""
        return cls(
            context_type=ContextType.VIRTUAL_MACHINE,
            vm_name=vm_name,
            **kwargs
        )

    @classmethod
    def from_website(
        cls,
        url: str,
        browser: Optional[str] = None,
        profile: Optional[str] = None,
        **kwargs
    ) -> "Context":
        """Creates a WEBSITE, BROWSER_WEBSITE, or BROWSER_PROFILE_WEBSITE Context."""
        if browser and profile:
            ctype = ContextType.BROWSER_PROFILE_WEBSITE
        elif browser:
            ctype = ContextType.BROWSER_WEBSITE
        else:
            ctype = ContextType.WEBSITE

        return cls(
            context_type=ctype,
            url=url,
            browser=browser,
            profile=profile,
            **kwargs
        )

    @classmethod
    def from_browser_group(cls, browser: str, profile: str, group: str, **kwargs) -> "Context":
        """Creates a BROWSER_PROFILE_GROUP Context."""
        return cls(
            context_type=ContextType.BROWSER_PROFILE_GROUP,
            browser=browser,
            profile=profile,
            group=group,
            **kwargs
        )

    @classmethod
    def from_documents(cls, documents: List[str], **kwargs) -> "Context":
        """Creates a DOCUMENTS Context."""
        return cls(
            context_type=ContextType.DOCUMENTS,
            documents=documents,
            **kwargs
        )

    @classmethod
    def from_legacy(cls, config: Dict[str, Any]) -> Optional["Context"]:
        """
        Extracts or converts legacy project/resource configuration into a Context.
        Preserves backward compatibility for stored workspaces.
        """
        if not config:
            return None

        # If already configured with context
        if "context" in config and isinstance(config["context"], dict):
            return cls(**config["context"])

        # Legacy project_path
        if "project_path" in config and config["project_path"]:
            p = str(config["project_path"])
            target_type = str(config.get("target_type", "")).lower()
            is_folder = True if "folder" in target_type else None
            return cls.from_path(p, is_folder=is_folder)

        # File or path
        if "path" in config and config["path"]:
            return cls.from_path(str(config["path"]))

        # Website / url
        if "url" in config and config["url"]:
            return cls.from_website(
                url=str(config["url"]),
                browser=config.get("browser"),
                profile=config.get("profile")
            )

        # Browser group
        if "group" in config or "group_name" in config:
            return cls(
                context_type=ContextType.BROWSER_PROFILE_GROUP,
                browser=config.get("browser"),
                profile=config.get("profile"),
                group=config.get("group") or config.get("group_name")
            )

        # Virtual machine
        if "vm_name" in config and config["vm_name"]:
            return cls.from_vm(str(config["vm_name"]))

        return None
