"""code_entities/
├── metadata/
│   ├── schema.bin          # 数据模式
│   └── statistics.bin      # 统计信息
├── data/
│   ├── entities_0.bin      # 实体数据文件
│   ├── entities_1.bin      # 按文件或类型分片
│   └── ...
├── index/
│   ├── by_file.bin         # 文件路径索引
│   ├── by_type.bin         # 类型索引
│   ├── by_name.bin         # 名称索引
│   ├── spatial.bin         # 空间位置索引（行号）
│   └── parent_child.bin    # 父子关系索引
└── cache/
    └── hot_entities.bin    # 热数据缓存"""
import struct
import pickle
import os
import csv
from typing import List, Dict, Any, Optional, Tuple
import json
import zlib
from dataclasses import dataclass
from collections import defaultdict
from code_entity import CodeEntity
from LLM import zhipuCaller
from config import config
class CodeEntityStorage:
    """代码实体存储 - 二进制文件 + Neo4j CSV导出"""

    # 固定大小记录格式: QIIHHIIHHBQBQ (64字节)
    RECORD_FORMAT = 'QIIHHIIHHBQBQ'
    RECORD_SIZE = 64

    def __init__(self, base_dir: str, neo4j_dir: str):
        self.llm = zhipuCaller()
        self.base_dir = base_dir
        self.neo4j_dir = neo4j_dir

        # 记录大小
        self.root_size = self.RECORD_SIZE
        self.node_size = self.RECORD_SIZE

        # 初始化目录
        self._init_directories()

        # 文件路径
        self.root_dir = os.path.join(base_dir, 'root')
        self.node_dir = os.path.join(base_dir, 'node')

        # 文件表和计数
        self.file_table = {}
        self.file_count = 0

        # 类型编码
        self.type_codes = {'class': 1, 'function': 2, 'call': 3}
        self.next_type_code = 4

        # 连接类型编码
        self.connect_codes = {'belong': 1, 'call': 2, 'inherit': 3, 'import': 4, 'reference': 5}
        self.next_connect_code = 6

        # 索引缓存 - 避免重复构建
        self._root_index_cache = {}

    def _init_directories(self):
        """初始化所有必需的目录"""
        for subdir in ['root', 'node']:
            os.makedirs(os.path.join(self.base_dir, subdir), exist_ok=True)
        for subdir in ['node', 'root', 'link']:
            os.makedirs(os.path.join(self.neo4j_dir, subdir), exist_ok=True)

    def get_file_count(self):
        return self.file_count

    def get_file_table(self):
        return self.file_table

    @staticmethod
    def file_path_standardize(file_name):
        """标准化文件路径"""
        return file_name.replace('\\', '/')

    def _get_or_create_type_code(self, type_name: str) -> int:
        """获取或创建类型编码"""
        if type_name not in self.type_codes:
            self.type_codes[type_name] = self.next_type_code
            self.next_type_code += 1
        return self.type_codes[type_name]

    def _get_or_create_connect_code(self, connect_type: str) -> int:
        """获取或创建连接类型编码"""
        if connect_type not in self.connect_codes:
            self.connect_codes[connect_type] = self.next_connect_code
            self.next_connect_code += 1
        return self.connect_codes[connect_type]

    def _write_variable_fields(self, entity, file_id: int, is_node: bool = False) -> int:
        """写入变长字段，返回偏移量"""
        var_file = os.path.join(self.node_dir, f'node_var{file_id}.bin')
        with open(var_file, 'ab') as f:
            offset = f.tell()
            var_data = {'file_path': entity.file_path, 'name': entity.name}

            if is_node and entity.defination_range:
                var_data['defination_file_path'] = entity.defination_range.get('absolutePath', 'NONE')

            # 压缩存储
            serialized = json.dumps(var_data).encode('utf-8')
            compressed = zlib.compress(serialized, level=3)

            f.write(struct.pack('I', len(compressed)))
            f.write(compressed)
            return offset

    def _read_variable_fields(self, offset: int, file_id: int) -> dict:
        """读取变长字段"""
        var_file = os.path.join(self.node_dir, f'node_var{file_id}.bin')
        with open(var_file, 'rb') as f:
            f.seek(offset)
            length = struct.unpack('I', f.read(4))[0]
            compressed = f.read(length)
            serialized = zlib.decompress(compressed)
            return json.loads(serialized.decode('utf-8'))
   
    def _pack_entity_data(self, entity, entity_id: int, type_code: int, connect_code: int, var_offset: int) -> bytes:
        """打包实体数据为二进制格式"""
        def_range = entity.defination_range or {}
        return struct.pack(
            self.RECORD_FORMAT,
            entity_id,
            entity.start_line,
            entity.end_line,
            entity.start_col,
            entity.end_col,
            def_range.get('start_line', 0),
            def_range.get('end_line', 0),
            def_range.get('start_col', 0),
            def_range.get('end_col', 0),
            type_code,
            entity.parent_id if entity.parent_id >= 0 else entity_id,
            connect_code,
            var_offset
        )

    def _store_roots(self, roots: List[CodeEntity], file_id: int):
        """存储根节点（Module/Class/Function）"""
        bin_path = os.path.join(self.root_dir, f'root{file_id}.bin')
        csv_path = os.path.join(self.neo4j_dir, 'root', f'root{file_id}.csv')

        # 写入二进制文件
        with open(bin_path, 'ab') as f:
            for root in roots:
                type_code = self._get_or_create_type_code(root.type)
                connect_code = self._get_or_create_connect_code(root.connect_type)
                var_offset = self._write_variable_fields(root, file_id, is_node=False)
                data = self._pack_entity_data(root, root.id, type_code, connect_code, var_offset)
                f.write(data)

        # 写入CSV文件（用于Neo4j导入）
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'name', 'type', 'file_id', 'parent_id', 'start_line', 'end_line',
                           'start_col', 'end_col', 'defination_range_start_line', 'defination_range_end_line',
                           'defination_range_start_col', 'defination_range_end_col', 'source_code', 'LLM_return'])

            for root in roots:
                llm_return = self.llm.get_ori_(root.source_code) if root.type == 'function' else 'sth'
                def_range = root.defination_range or {}
                writer.writerow([
                    root.id, root.name, root.type, file_id,
                    root.parent_id if root.parent_id >= 0 else root.id,
                    root.start_line, root.end_line, root.start_col, root.end_col,
                    def_range.get('start_line', 0), def_range.get('end_line', 0),
                    def_range.get('start_col', 0), def_range.get('end_col', 0),
                    root.source_code, llm_return
                ])

    def _store_nodes(self, points: List[CodeEntity], file_id: int):
        """存储节点（调用、变量等）"""
        bin_path = os.path.join(self.node_dir, f'node{file_id}.bin')
        csv_path = os.path.join(self.neo4j_dir, 'node', f'node{file_id}.csv')

        # 写入二进制文件
        with open(bin_path, 'wb') as f:
            for idx, point in enumerate(points):
                type_code = self._get_or_create_type_code(point.type)
                connect_code = self._get_or_create_connect_code(point.connect_type)
                var_offset = self._write_variable_fields(point, file_id, is_node=True)

                def_range = point.defination_range or {}
                data = struct.pack(
                    self.RECORD_FORMAT,
                    idx,
                    point.start_line,
                    point.end_line,
                    point.start_col,
                    point.end_col,
                    def_range.get('range', {}).get('start', {}).get('line', 0),
                    def_range.get('range', {}).get('end', {}).get('line', 0),
                    def_range.get('range', {}).get('start', {}).get('character', 0),
                    def_range.get('range', {}).get('end', {}).get('character', 0),
                    type_code,
                    point.parent_id if isinstance(point.parent_id, int) else 0,
                    connect_code,
                    var_offset
                )
                f.write(data)

        # 写入CSV文件
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'name', 'file_id', 'parent_id'])
            for idx, point in enumerate(points):
                writer.writerow([idx, point.name, file_id, point.parent_id if point.parent_id >= 0 else idx])

    def store_file(self, roots: List[CodeEntity], points: List[CodeEntity], file_path: str):
        """存储一个文件的所有实体"""
        file_id = self.file_count
        self.file_table[file_path] = {
            'file_id': file_id,
            'root_num': len(roots),
            'node_num': len(points)
        }

        print(f"===========roots=========== (file {file_id})")
        self._store_roots(roots, file_id)
        self._store_nodes(points, file_id)

        self.file_count += 1
        
    def link_all_definations(self):
        #print("linking all...")
        for i in range(self.file_count):
            self.link_definations(i)
        #print("all linked.")
    def _build_root_index(self, file_id: int) -> dict:
        """为根节点文件构建索引 - 避免重复扫描，使用缓存"""
        if file_id in self._root_index_cache:
            return self._root_index_cache[file_id]

        index = {}
        root_file = os.path.join(self.root_dir, f'root{file_id}.bin')

        if not os.path.exists(root_file):
            return index

        with open(root_file, 'rb') as f:
            while True:
                data = f.read(self.root_size)
                if len(data) < self.root_size:
                    break
                fields = struct.unpack(self.RECORD_FORMAT, data)
                entity_id, _, _, _, _, dsli, deli, dscol, decol = fields[:9]
                # 使用定义范围作为键
                key = (dsli, deli, dscol, decol)
                index[key] = entity_id

        self._root_index_cache[file_id] = index
        return index

    def link_definations(self, file_id):
        """链接定义 - 优化版本，使用索引避免O(n²)复杂度"""
        node_file = os.path.join(self.node_dir, f'node{file_id}.bin')
        if not os.path.exists(node_file):
            return

        requests = defaultdict(list)
        definitions = []

        # 第一步：读取节点文件，收集所有需要链接的请求
        with open(node_file, 'rb') as f:
            entity_id = 0
            while True:
                data = f.read(self.node_size)
                if len(data) < self.node_size:
                    break

                fields = struct.unpack(self.RECORD_FORMAT, data)
                _, _, _, _, _, dsli, deli, dscol, decol, _, _, _, var_offset = fields

                # 读取变长字段
                var_fields = self._read_variable_fields(var_offset, file_id)
                path = self.file_path_standardize(var_fields.get('defination_file_path', 'None'))

                if path != "None" and path in self.file_table:
                    f_id = self.file_table[path]['file_id']
                    requests[f_id].append({
                        "entity_id": entity_id,
                        "key": (dsli, deli, dscol, decol)
                    })

                entity_id += 1

        # 第二步：为每个目标文件构建索引并批量匹配
        for target_file_id, request_list in requests.items():
            root_index = self._build_root_index(target_file_id)

            for req in request_list:
                if req["key"] in root_index:
                    definitions.append({
                        "target": root_index[req["key"]],
                        "target_file": target_file_id,
                        "source": req["entity_id"],
                        "source_file": file_id
                    })

        # 第三步：批量写入CSV
        link_csv = os.path.join(self.neo4j_dir, 'link', f'link{file_id}.csv')
        with open(link_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['target', 'source', 'target_file', 'source_file'])
            writer.writerows([
                [d["target"], d["source"], d["target_file"], d["source_file"]]
                for d in definitions
            ])

if __name__ == '__main__':
    loader = CodeEntityStorage("c:/Users/86151/Desktop/dp/old_draft/analyzed_data")
    #loader.load_entities()

