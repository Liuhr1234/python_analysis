"""集中配置管理"""
import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class Config:
    # Neo4j配置
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "Liu040820"

    # 路径配置
    aim_path: str = "C:/Users/86151/AppData/Local/Programs/pyxll-5.12.0-x64-py312/Drisk"
    storage_base_dir: str = "c:/Users/86151/Desktop/dp/old_draft/analyzed_data"
    neo4j_import_dir: str = "C:/neo4j-community-5.15.0/import"

    # 性能配置
    page_size_kb: int = 64
    max_cache_size: int = 10000
    batch_size: int = 100  # 批量处理大小

    # LSP配置
    lsp_timeout: int = 30

    @classmethod
    def from_env(cls) -> 'Config':
        """从环境变量加载配置"""
        return cls(
            neo4j_uri=os.getenv('NEO4J_URI', cls.neo4j_uri),
            neo4j_user=os.getenv('NEO4J_USER', cls.neo4j_user),
            neo4j_password=os.getenv('NEO4J_PASSWORD', cls.neo4j_password),
            aim_path=os.getenv('AIM_PATH', cls.aim_path),
            storage_base_dir=os.getenv('STORAGE_BASE_DIR', cls.storage_base_dir),
            neo4j_import_dir=os.getenv('NEO4J_IMPORT_DIR', cls.neo4j_import_dir),
        )

# 全局配置实例
config = Config.from_env()
