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
class CodeEntityStorage:
    """
    CodeEntity的外存存储系统
    使用列式存储 + 索引 + 压缩
    
    # 固定长度的字段格式
    FIELD_FORMATS = {
        'id': 'Q',           # 8字节无符号整数
        'start_line': 'I',   # 4字节无符号整数
        'end_line': 'I',     # 4字节无符号整数
        'start_col': 'H',    # 2字节无符号短整
        'end_col': 'H',      # 2字节无符号短整
        'type_code': 'B',    # 1字节类型编码
        'parent_id': 'Q',    # 8字节父节点ID
        'connect_type': 'B', # 1字节连接类型编码
    }
    
    # 变长字段单独存储
    VARIABLE_FIELDS = ['file_path', 'name']
    """

    def __init__(self, base_dir: str, neo4j_dir: str, page_size_kb: int = 64):
        self.llm = zhipuCaller()
        self.base_dir = base_dir
        self.neo4j_dir = neo4j_dir
        self.page_size = page_size_kb * 1024
        self.root_size = 64
        self.node_size = 64
        self.link_size = 32
        # 创建目录
        for subdir in ['data', 'index', 'metadata', 'cache']:
            os.makedirs(os.path.join(base_dir, subdir), exist_ok=True)
        for subdir in ['node', 'root', 'link', 'index']:
            os.makedirs(os.path.join(neo4j_dir, subdir), exist_ok=True)
        # 文件路径
        self.root_dir = os.path.join(base_dir, 'root')
        os.makedirs(self.root_dir, exist_ok=True)
        self.node_dir = os.path.join(base_dir, 'node')
        os.makedirs(self.node_dir, exist_ok=True)
        self.meta_file = os.path.join(base_dir, 'metadata', 'meta.bin')
        self.data_file = os.path.join(base_dir, 'data', 'entities.bin')
        self.var_file = os.path.join(base_dir, 'data', 'variables.bin')
        
        # 索引文件
        self.index_files = {
            'file': os.path.join(base_dir, 'index', 'by_file.idx'),
            'type': os.path.join(base_dir, 'index', 'by_type.idx'),
            'name': os.path.join(base_dir, 'index', 'by_name.idx'),
            'spatial': os.path.join(base_dir, 'index', 'spatial.idx'),
            'parent': os.path.join(base_dir, 'index', 'parent.idx'),
            'range': os.path.join(base_dir, 'index', 'range.idx')
        }
        # 内存缓存
        self.cache = {}
        self.max_cache_size = 10000
        # 文件表
        self.file_table = {}
        self.file_count = 0
        # 统计信息
        self.stats = {
            'entity_count': 0,
            'file_count': 0,
            'type_dist': defaultdict(int)
        }
        
        # 类型编码映射
        self.type_codes = {
            'class': 1,
            'function': 2,
            'call':3
        }
        self.reverse_type_codes = {v: k for k, v in self.type_codes.items()}
        self.next_type_code = 4
        
        # 连接类型编码
        self.connect_codes = {
            'belong': 1,
            'call': 2,
            'inherit': 3,
            'import': 4,
            'reference': 5
        }
        self.next_connect_code = 6
        self.reverse_connect_codes = {v: k for k, v in self.connect_codes.items()}
        
        self._init_storage()

    def get_file_count(self):
        return self.file_count
    
    def _init_storage(self):
        """初始化存储文件"""
        if not os.path.exists(self.meta_file):
            # 创建新的存储
            self._create_new_storage()
        else:
            # 加载现有存储
            self._load_metadata()
    
    def _create_new_storage(self):
        """创建新的存储文件"""
        with open(self.meta_file, 'wb') as f:
            # 写入魔数和版本
            f.write(b'CODEENTITY\x00')  # 魔数
            f.write(struct.pack('I', 1))  # 版本
            
            # 写入初始统计信息
            stats_data = pickle.dumps(self.stats)
            f.write(struct.pack('I', len(stats_data)))
            f.write(stats_data)
            
            # 写入类型编码
            type_data = pickle.dumps(self.type_codes)
            f.write(struct.pack('I', len(type_data)))
            f.write(type_data)
    
    def _load_metadata(self):
        """加载元数据"""
        with open(self.meta_file, 'rb') as f:
            magic = f.read(11)
            if magic != b'CODEENTITY\x00':
                raise ValueError("无效的文件格式")
            
            version = struct.unpack('I', f.read(4))[0]
            
            stats_len = struct.unpack('I', f.read(4))[0]
            self.stats = pickle.loads(f.read(stats_len))
            
            type_len = struct.unpack('I', f.read(4))[0]
            self.type_codes = pickle.loads(f.read(type_len))
            self.reverse_type_codes = {v: k for k, v in self.type_codes.items()}
            self.next_type_code = max(self.type_codes.values(), default=0) + 1

    def get_file_table(self):
        """获取文件表"""
        return self.file_table
    def file_path_standardize(self, file_name):
        return file_name.replace('\\', '/')

    def _write_variable_fields(self, entity, kind=None) -> int:
        """写入变长字段，返回偏移量"""
        with open(self.node_dir+'/node_var'+str(self.file_count)+'.bin', 'ab') as f:
            # 记录当前偏移
            offset = f.tell()
            var_data = {
                'file_path': entity.file_path,
                'name': entity.name
            }
            if kind == 'node':
                # 序列化变长字段
                var_data['defination_file_path'] = entity.defination_range['absolutePath'] if entity.defination_range else "NONE"
            
            # 压缩存储
            serialized = json.dumps(var_data).encode('utf-8')
            compressed = zlib.compress(serialized, level=3)
            
            # 写入长度和数据
            f.write(struct.pack('I', len(compressed)))
            f.write(compressed)
            
            return offset

    def _read_variable_fields(self, offset: int, file_id: int) -> Dict[str, str]:
        """读取变长字段"""
        with open(self.node_dir+'/node_var'+str(file_id)+'.bin', 'rb') as f:
            f.seek(offset)
            
            # 读取长度
            length = struct.unpack('I', f.read(4))[0]
            # 读取压缩数据
            compressed = f.read(length)
            
            # 解压和解码
            serialized = zlib.decompress(compressed)
            return json.loads(serialized.decode('utf-8'))
   
    def store_file(self, roots ,points ,file_path):
        node_num=0 
        # 添加文件表项
        self.file_table[file_path]={'file_id':self.file_count,'node_num':0,'root_num':0}
        #添加根节点表项
        #写入bin
        with open(self.root_dir+'/root'+str(self.file_count)+'.bin', 'ab') as f:
            print("===========roots===========")
            for root in roots:
                self.file_table[file_path]['root_num']+=1
                # 编码类型
                if root.type not in self.type_codes:
                    self.type_codes[root.type] = self.next_type_code
                    self.reverse_type_codes[self.next_type_code] = root.type
                    self.next_type_code += 1
                type_code = self.type_codes[root.type]
                # 编码连接类型
                if root.connect_type not in self.connect_codes:
                    self.connect_codes[root.connect_type] = self.next_connect_code
                    self.reverse_connect_codes[self.next_connect_code] = root.connect_type
                    self.next_connect_code += 1
                connect_code = self.connect_codes[root.connect_type]
                var_offset = self._write_variable_fields(root)
                print("  ", root.name, root.id, root.start_line, root.end_line, root.start_col, root.end_col, type_code, root.parent_id ,connect_code, var_offset)
                # 打包数据
                data = struct.pack(
                    'QIIHHIIHHBQBQ',  # 对应FIELD_FORMATS的顺序
                    root.id,
                    root.start_line,
                    root.end_line,
                    root.start_col,
                    root.end_col,
                    root.defination_range['start_line'] if root.defination_range else 0,
                    root.defination_range['end_line'] if root.defination_range else 0,
                    root.defination_range['start_col'] if root.defination_range else 0,
                    root.defination_range['end_col'] if root.defination_range else 0,
                    type_code,
                    root.parent_id if root.parent_id>=0 else root.id,
                    connect_code,
                    var_offset
                )
            
                f.write(data)
        #写入csv
        with open(self.neo4j_dir+ '/root/root' + str(self.file_count) +'.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['id','name', 'type','file_id', 'parent_id', 'end_line', 'start_line', 'end_col', 'start_col', 'defination_range_start_line', 'defination_range_end_line', 'defination_range_start_col', 'defination_range_end_col', 'source_code',"LLM_return"])
            
            for root in roots:
                llm_return = 'sth'
                if(root.type == 'function'):
                    llm_return = self.llm.get_ori_(root.source_code)
                writer.writerow([root.id, root.name, root.type ,self.file_count, root.parent_id if root.parent_id>=0 else root.id,
                    root.start_line,
                    root.end_line,
                    root.start_col,
                    root.end_col,
                    root.defination_range['start_line'] if root.defination_range else 0,
                    root.defination_range['end_line'] if root.defination_range else 0,
                    root.defination_range['start_col'] if root.defination_range else 0,
                    root.defination_range['end_col'] if root.defination_range else 0,
                    root.source_code,
                    llm_return])
        #添加节点表项
        #写入bin
        with open(self.node_dir+'/node'+str(self.file_count)+'.bin', 'wb') as f:
            #print("=========points==========")
            for root in points:
                self.file_table[file_path]['node_num']+=1
                # 编码类型
                if root.type not in self.type_codes:
                    self.type_codes[root.type] = self.next_type_code
                    self.reverse_type_codes[self.next_type_code] = root.type
                    self.next_type_code += 1
                type_code = self.type_codes[root.type]
        
                # 编码连接类型
                if root.connect_type not in self.connect_codes:
                    self.connect_codes[root.connect_type] = self.next_connect_code
                    self.reverse_connect_codes[self.next_connect_code] = root.connect_type
                    self.next_connect_code += 1
                connect_code = self.connect_codes[root.connect_type]
                #print(var_offset, root.name, root.id, root.start_line, root.end_line, root.start_col) 
                #print(root.defination_range)
                #print(root.defination_range['range']['start']['line'] if root.defination_range else 0,
                #    root.defination_range['range']['end']['line'] if root.defination_range else 0,
                #    root.defination_range['range']['start']['character'] if root.defination_range else 0,
                #    root.defination_range['range']['end']['character'] if root.defination_range else 0,
                #    root.type, root.connect_type)
                var_offset = self._write_variable_fields(root,'node')
                # 打包数据
                data = struct.pack(
                    'QIIHHIIHHBQBQ',  
                    node_num,
                    root.start_line,
                    root.end_line,
                    root.start_col,
                    root.end_col,
                    root.defination_range['range']['start']['line'] if root.defination_range else 0,
                    root.defination_range['range']['end']['line'] if root.defination_range else 0,
                    root.defination_range['range']['start']['character'] if root.defination_range else 0,
                    root.defination_range['range']['end']['character'] if root.defination_range else 0,
                    type_code,
                    root.parent_id if isinstance(root.parent_id, int) else 0,
                    connect_code,
                    var_offset
                )
                node_num += 1
            
                f.write(data)
        node_num = 0
        #写入csv
        with open(self.neo4j_dir+ '/node/node' + str(self.file_count) +'.csv', 'w', newline='', encoding='utf-8') as f:

            writer = csv.writer(f)
            writer.writerow(['id','name', 'file_id', 'parent_id'])
            for point in points:
                writer.writerow([node_num, point.name, self.file_count, point.parent_id if root.parent_id>=0 else root.id])
                node_num += 1
        #TODO:添加文件范围索引
        self.file_count+=1
        
    def link_all_definations(self):
        #print("linking all...")
        for i in range(self.file_count):
            self.link_definations(i)
        #print("all linked.")
    def link_definations(self, file_id):
        #print(" ",file_id,"linking...")
        requests = {}
        definitions = []
        node_id = 0
        # 读取所有请求
        with open(self.node_dir+'/node'+str(file_id)+'.bin', 'rb') as f:
            while True:
                #f.seek(root_id*self.node_size)
                # 读取固定字段
                data = f.read(self.node_size)
                if len(data) < self.node_size:
                    break
            
                fields = struct.unpack('QIIHHIIHHBQBQ', data)
                entity_id, start_line, end_line, start_col, end_col, \
                dsli,deli,dscol,decol,\
                type_code, parent_id, connect_code, var_offset = fields
                #print("     ",entity_id, start_line, end_line, start_col, end_col, \
                #dsli,deli,dscol,decol,\
                #type_code, parent_id, connect_code, var_offset)
                # 读取变长字段
                var_fields = self._read_variable_fields(var_offset, file_id)
                #print("     var_fields:",var_fields)

                # 寻找定义节点
                path=self.file_path_standardize(var_fields['defination_file_path'])
                if path =="None":
                    continue
                #print("     getting defination_path...", path)
                if path in self.file_table:
                    #print("     defination_path:",self.file_table[path])
                    f_id=self.file_table[path]['file_id']
                    if f_id not in requests:
                        requests[f_id]=[]
                    requests[f_id].append({"entity_id":entity_id,"root_num":self.file_table[path]['root_num'],\
                                    'dscol':dscol,"decol":decol,"dsli":dsli,"deli":deli})
                # 外部调用/错误
                #else:
                    #print("     can't find!")
                node_id += 1
        # 处理需求
        #print("-- processing requests...")
        #print(requests)
        for key, request in requests.items():
            #print("     processing root",key)
            with open(self.root_dir+'/root'+str(key)+'.bin', 'rb') as f:
                for r in request:
                    f.seek(0)
                    data = f.read(self.root_size)
                    while len(data) >= self.root_size:
                        fields = struct.unpack('QIIHHIIHHBQBQ', data)
                        entity_id, start_line, end_line, start_col, end_col, \
                        dsli,deli,dscol,decol,\
                        type_code, parent_id, connect_code, var_offset = fields
                        #print(entity_id, start_line, end_line, start_col, end_col, r['dsli'], r['deli'], r['dscol'], r['decol'])
                        if dsli == r['dsli'] and deli == r['deli'] and dscol == r['dscol'] and decol == r['decol']:
                            definitions.append({"target":entity_id,"target_file":key, "source":r["entity_id"], "source_file":file_id})
                            #print(r["entity_id"], "get_entity!", entity_id, key)
                            break
                        data = f.read(self.root_size)
        # 保存所有的调用关系到文件中
        with open(self.neo4j_dir+ '/link/link' + str(file_id) +'.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['target', 'source', 'target_file', 'source_file'])
            for definition in definitions:
                writer.writerow([definition["target"],
                    definition["source"],
                    definition["target_file"],
                    definition["source_file"]]
                )
        #print("  link", file_id, "done with", node_id, "nodes linked.")

if __name__ == '__main__':
    loader = CodeEntityStorage("c:/Users/86151/Desktop/dp/old_draft/analyzed_data")
    #loader.load_entities()

