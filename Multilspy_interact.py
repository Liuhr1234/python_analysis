from multilspy import SyncLanguageServer
from multilspy.multilspy_config import MultilspyConfig
from multilspy.multilspy_logger import MultilspyLogger
import time 
import ast

class MyMultilspyConfig:
    def __init__(self, abs_path, code_language="python"):
        self.code_language = code_language
        self.config = MultilspyConfig.from_dict({"code_language": self.code_language})
        self.logger = MultilspyLogger()
        self.lsp = SyncLanguageServer.create(self.config, self.logger, abs_path)

    def get_lsp_request_document_symbols(self, relative_path):
        with self.lsp.start_server():
            result = self.lsp.request_document_symbols(relative_path)
        return result

    def get_all_definition(self, relative_path, ranges):
        """批量获取所有定义 - 复用同一个server连接"""
        with self.lsp.start_server():
            for l in ranges:
                r = self.lsp.request_definition(relative_path, l.end_line - 1, l.end_col)[0]
                l.defination_range = r if r != "NONE" else None
    
if __name__ == '__main__':
    ap="C:/Users/86151/Desktop/dp/python-analysis/test_codes/"
    rp="test1.py"
    test = MyMultilspyConfig(ap)
    print("get_lsp_request_document_symbols")
    t1=time.time()
    result=test.get_lsp_request_document_symbols(rp)
    result=test.get_lsp_request_definition(rp, 5, 2)
    print(result)
    t2=time.time()
    test.test1(rp, 16, 18)
    t3=time.time()
    print("time:", t2-t1, t3-t2)
    ast.parse("""class test1:
    def __init__(self, name="test1"):
        self.name = name
        self.description = "This is a test class"
        self.age = 30
        self.age2 = 40

    def print_name(self, node):
        if self.age:
            print(self.age+self.age2)
        return node.id

    def print_description(self):
        for i in range(10):
            print(a)
            a=3
            self.print_name(a)""")
    

''''''
'''
对返回值kind的进一步阐述：
2：引用的外部模块(module)
3: 引用的外部类(class)
5：类定义(class)
6：函数(def)
7；类内元素
13：类型实体
'''