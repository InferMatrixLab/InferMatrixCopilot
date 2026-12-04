"""OS-released advisory locks for Strict run and worktree coordination."""

from __future__ import annotations

import errno
import os
import time

if os.name == "nt":
    import ctypes
    import msvcrt
    from ctypes import wintypes

    class _Overlapped(ctypes.Structure):
        _fields_ = [
            ("internal", ctypes.c_size_t),
            ("internal_high", ctypes.c_size_t),
            ("offset", wintypes.DWORD),
            ("offset_high", wintypes.DWORD),
            ("event", wintypes.HANDLE),
        ]

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _lock_file = _kernel.LockFileEx
    _lock_file.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                           wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(_Overlapped)]
    _lock_file.restype = wintypes.BOOL
    _unlock_file = _kernel.UnlockFileEx
    _unlock_file.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                             wintypes.DWORD, ctypes.POINTER(_Overlapped)]
    _unlock_file.restype = wintypes.BOOL

    _FAIL_IMMEDIATELY = 1
    _EXCLUSIVE_LOCK = 2
    _LOCK_VIOLATION = 33
    _fcntl = None
else:
    try:
        import fcntl as _fcntl
    except ImportError:
        _fcntl = None


class FileLockingUnavailable(RuntimeError):
    """The platform cannot provide the process-wide locking Strict needs."""


def supports_file_locking() -> bool:
    return os.name == "nt" or _fcntl is not None


def require_file_locking() -> None:
    if not supports_file_locking():
        raise FileLockingUnavailable("OS file locking is unavailable on this platform")


def try_lock(fd: int, *, shared: bool = False) -> bool:
    """Return False for contention. Propagate filesystem and descriptor errors."""
    require_file_locking()
    if os.name == "nt":
        flags = _FAIL_IMMEDIATELY | (0 if shared else _EXCLUSIVE_LOCK)
        # Windows permits locks beyond EOF, so even an empty lock file works.
        if _lock_file(msvcrt.get_osfhandle(fd), flags, 0, 1, 0, ctypes.byref(_Overlapped())):
            return True
        error = ctypes.get_last_error()
        if error == _LOCK_VIOLATION:
            return False
        raise ctypes.WinError(error)
    mode = _fcntl.LOCK_SH if shared else _fcntl.LOCK_EX
    try:
        _fcntl.flock(fd, mode | _fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK):
            return False
        raise
    return True


def lock(fd: int, *, timeout: float | None = None) -> bool:
    """Take an exclusive lock, waiting indefinitely by default."""
    deadline = None if timeout is None else time.monotonic() + timeout
    while not try_lock(fd):
        if deadline is not None and time.monotonic() >= deadline:
            return False
        time.sleep(0.05)
    return True


def unlock(fd: int) -> None:
    if os.name == "nt":
        if not _unlock_file(msvcrt.get_osfhandle(fd), 0, 1, 0, ctypes.byref(_Overlapped())):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        _fcntl.flock(fd, _fcntl.LOCK_UN)
