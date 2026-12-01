# file_locking.py —— 规范

<!-- verified-against: 2026-12-01 -->

Strict 的预约、状态和 worktree 使用同一组操作系统文件锁原语。POSIX 使用 `flock`，Windows 使用 `LockFileEx` 锁定从偏移 0 开始的一个字节，支持空锁文件。

- `try_lock` 支持共享和排他模式，只在锁被占用时返回 `False`，其余错误由调用者处理。
- `lock` 等待排他锁，可指定超时。`unlock` 在同一个描述符上释放锁。描述符关闭或进程退出后，由操作系统释放剩余锁。
- 持有者和等待者必须竞争同一个锁文件。调用者不得在释放锁时删除该文件。
- 无系统锁的平台保留旧的单进程 CLI 降级。Strict 在预约和创建 worktree 前调用 `require_file_locking` 拒绝不受保护的执行。

`test_run_lifecycle.py` 验证跨进程排他、进程退出后的释放，以及共享持有者和排他持有者之间的互斥。
