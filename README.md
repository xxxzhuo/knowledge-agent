# Digital Asset Registry (Raw Layer)

## Prerequisites
- Python 3.11+
- PostgreSQL client (`psql`)
- Redis 服务（本地或远程）

## Quick start
1. 复制环境文件：`cp .env.example .env`，根据实际 DSN、RAW_ROOT、Redis 地址修改。
2. 启动基础服务（无 Docker）：
   - Postgres：`brew services start postgresql@15` 或自行启动，并保证库/用户就绪。
   - Redis：`brew services start redis` 或其他方式启动，端口与 .env 保持一致。
3. 初始化 DB schema：`./scripts/init_db.sh`（使用 `POSTGRES_DSN`）。
4. Python 环境：
   - `python -m venv .venv && source .venv/bin/activate`
   - `pip install -r requirements.txt`
5. 运行扫描（可由 Airflow 调度）：`python -m src.registry.scanner`（支持 `BATCH_NAME` 标记批次）。
6. 运行 Worker（可多进程/多实例）：`python -m src.registry.worker`（Redis 列表阻塞消费）。
7. Airflow（可选编排）：
   - 设置 `AIRFLOW_HOME`，加载 `.env`。
   - `airflow db init`; `airflow users create ...`。
   - 确认 `airflow/dags` 在 DAG 路径。
   - 启动 `airflow webserver` 与 `airflow scheduler`。
   - DAG: `scan_and_enqueue`（日常扫描）、`integrity_audit`（周度抽样校验）。
8. Postgres schema：见 `sql/asset_registry.sql`。

## Config hints
- 关键变量：`POSTGRES_DSN`, `RAW_ROOT`, `REDIS_HOST`, `REDIS_PORT`, `REDIS_RAW_LIST`, `AIRFLOW_DAG_OWNER`, `AIRFLOW_SCHEDULE`。
- 根据吞吐调整 Redis（本地单节点或外部服务）；`HASH_CHUNK_SIZE` 平衡哈希性能与内存。

## Operations
- Duplicate/version rules enforced in `src/registry/worker.py` via hash + version logic and audit logging.
- Integrity audit DAG re-hashes active docs and logs `checksum_failed`/`deleted`.
- Storage layout expected: `/raw-data/{vendor}/{series}/{product}/{version}/file.ext`.
