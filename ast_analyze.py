import ast
import os
from code_entity import CodeEntity,import_class
from Multilspy_interact import MyMultilspyConfig
import time

function_name_do_not_need_analyze=["items","print", "isinstance", "str", "self", "len", "max", "min", "open", "range" ,"replace", "append"]


class Treebuilder:
    def __init__(self, dir_path ,path, fid, sp):
        self.tree = None
        self.fid = fid
        self.pdir=sp
        self.points = []#根节点包含类型Module,class,function,global,global_module 
        self.imports =[]
        self.path = path
        self.dir_path = dir_path
        self.lsp_server = MyMultilspyConfig(dir_path)
        result= self.lsp_server.get_lsp_request_document_symbols(path)
        self.definations = result[0]
        self.need_deal = []#调用包括对函数，类的调用
        self.class_inherit = []#类继承
        self.count = 1
        self.type31=[]
        self.type32=[]
        self.type4=[]
        self.type5=[]
        self.decorator_list = []
        with open(dir_path + "/" + path, "r", encoding="utf-8") as f:
            self.content = f.read()
        
    def build_tree(self, code):
        self.tree = ast.parse(code)
        #self.get_tree()
        self._analyze_node(self.tree)
        self.get_defination()
        self.set_roots_call_range()

    def get_defination(self):
        print("getting defination...")
        t1=time.time()
        results=self.lsp_server.get_all_definition(self.path, self.need_deal)
        t3=time.time()
        print("done", t3-t1)

    def read_range_from_string(self, a, b, c, d):
      """
      读取字符串第 a 行 b 列到第 c 行 d 列的内容（行列均从 1 开始）
      参数:
          text: 输入字符串
          a, b: 起始行、列（含）
          c, d: 结束行、列（含）
      返回:
          字符串列表，每个元素对应一行的截取内容
      """
      if a > c or (a == c and b > d):
          raise ValueError("起始位置不能在结束位置之后")

      lines = self.content.splitlines()
      result = []
      for lineno in range(a, c + 1):
          if lineno > len(lines):
              break
          line = lines[lineno - 1]
          col_start = b - 1 if lineno == a else 0
          col_end = d if lineno == c else len(line)
          result.append(line[col_start:col_end])
      return "\n".join(result)

    def get_pid(self, node):
        p = node.parent
        while p.type !="Module" and p.type!="class":
            p = p.parent
        return p.id

# In[10]: 主要根节点
    def _analyze_node(self, node, parent=None, connect_type="belong"):
        #print("Node type:", type(node).__name__)
        if isinstance(node, ast.Module):
            new_point = CodeEntity(self.path, "Module", self.pdir.id, 0, 0, 0, self.path, None, id = 0)
            new_point.set_source_code(self.content)
            self.points.append(new_point)
            for stmt in node.body:
                self._analyze_node(stmt, parent=new_point, connect_type="direct_belong_module")


        elif isinstance(node, ast.ClassDef):
            self._analyze_class(node, parent=parent, connect_type=connect_type)


        elif isinstance(node, ast.FunctionDef):
            self._analyze_function(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.AsyncFunctionDef):
            self._analyze_asyncfunction(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Return):
            self._analyze_return(node, parent=parent, connect_type=connect_type)
        #elif isinstance(node, ast.Del):
        #    self._analyze_del(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Assign):
            self._analyze_assign(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.AugAssign):
            self._analyze_augassign(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.AnnAssign):
            self._analyze_annassign(node, parent=parent, connect_type=connect_type)
        

        elif isinstance(node, ast.For):
            self._analyze_for(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.AsyncFor):
            self._analyze_asyncfor(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.While):
            self._analyze_while(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.If):
            self._analyze_if(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.With):
            self._analyze_with(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.AsyncWith):
            self._analyze_asyncwith(node, parent=parent, connect_type=connect_type)


        elif isinstance(node, ast.Match):
            self._analyze_match(node, parent=parent, connect_type=connect_type)


        #elif isinstance(node, ast.Raise):
        #    self._analyze_raise(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Try):
            self._analyze_try(node, parent=parent, connect_type=connect_type)
        #elif isinstance(node, ast.TryStar):
        #    self._analyze_try_star(node, parent=parent, connect_type=connect_type)
        #elif isinstance(node, ast.Assert):
        #    self._analyze_assert(node, parent=parent, connect_type=connect_type)


        elif isinstance(node, ast.Import):
            self._analyze_import(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.ImportFrom):
            self._analyze_importfrom(node, parent=parent, connect_type=connect_type)


        elif isinstance(node, ast.Global):
            self._analyze_global(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Nonlocal):
            self._analyze_nonlocal(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Expr):
            self._analyze_expr(node, parent=parent, connect_type=connect_type)


        elif isinstance(node, ast.Compare):
            self._analyze_compare(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Call):
            self._analyze_call(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.FormattedValue):
            self._analyze_formattedvalue(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.JoinedStr):
            self._analyze_joinedstr(node, parent=parent, connect_type=connect_type)
        #elif isinstance(node, ast.Constant):#ignore constant
            #self._analyze_constant(node, parent=parent, connect_type=connect_type)

        elif isinstance(node, ast.Attribute):
            self._analyze_attribute(node, parent=parent, connect_type=connect_type) 
        #elif isinstance(node, ast.Subscript):
        #    self._analyze_subscript(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Starred):
            self._analyze_starred(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Name):
            self._analyze_name(node, parent=parent, connect_type=connect_type)
        #elif isinstance(node, ast.List):
        #    self._analyze_list(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.Tuple):
            self._analyze_tuple(node, parent=parent, connect_type=connect_type)

        if isinstance(node, ast.BinOp):
            return self._analyze_binop2(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.UnaryOp):
            return self._analyze_unaryop2(node, parent=parent, connect_type=connect_type)
        elif isinstance(node, ast.BoolOp):
            return self._analyze_boolop2(node, parent=parent, connect_type=connect_type)

    def _analyze_class(self, node, parent=None, connect_type="belong"):
        #print("Class name:", node.name)
        new_point = CodeEntity(self.path, "class", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, node.name, parent, connect_type=connect_type, id = self.count)
        new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
        self.count+=1
        self.points.append(new_point)
        for base in node.bases:
            self._analyze_node(base, parent=new_point, connect_type="inherit") 
        for stmt in node.body:
            self._analyze_node(stmt, parent=new_point)
        if parent != None:
            parent.add_child(new_point)

    def _analyze_function(self, node, parent=None, connect_type="belong"):
        #print("Function name:", node.name)
        type="function"
        if node.name == "__init__" and parent.type == "class":#对类的初始化函数特殊处理
            type="function_init"
        new_point = CodeEntity(self.path, type, node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, node.name, parent, connect_type=connect_type , id = self.count)
        new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
        self.count+=1
        for arg in node.args.args:
            #print("Argument:", arg.arg)
            new_point.add_need(arg.arg)
        for stmt in node.body:
            self._analyze_node(stmt, parent=new_point)
        if parent != None:
            parent.add_child(new_point)
        self.points.append(new_point)
        if (hasattr(node, "decorator_list")):
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Name):
                    dp=CodeEntity(self.path, "decorator", node.lineno-1, node.lineno-1, 0, 2, decorator.id, new_point, connect_type=connect_type, id = len(self.decorator_list))
                elif isinstance(decorator, ast.Call):
                    dp=CodeEntity(self.path, "decorator", node.lineno-1, node.lineno-1, 0, 2, decorator.func.id, new_point, connect_type=connect_type, id = len(self.decorator_list))
                if dp:
                    self.decorator_list.append(dp)

    def _analyze_asyncfunction(self, node, parent=None, connect_type="belong"):
        #print("Async function name:", node.name)
        new_point = CodeEntity(self.path, "asyncfunction", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, node.name, parent, connect_type=connect_type, id  = self.count)
        new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
        self.count+=1
        for arg in node.args.args:
            #print("Argument:", arg.arg)
            new_point.add_need(arg.arg)
        for stmt in node.body:
            self._analyze_node(stmt, parent=new_point)
        self.points.append(new_point)

# In[11]: 等式处理（return del）
    def _analyze_return(self, node, parent=None, connect_type="belong"):
        #print("Return!")
        if node.value:
            self._analyze_node(node.value, parent=parent, connect_type="return")

    def _analyze_del(self, node, parent=None, connect_type="belong"):
        return
        #print("Del:", node.targets)
        new_point = CodeEntity(self.path, "del", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, "del", parent, connect_type=connect_type)
        self.points.append(new_point)

    def _analyze_assign(self, node, parent=None, connect_type="belong"):
        #print("Assign:", node.col_offset,node.end_col_offset)
        if isinstance(node.targets[0], ast.Name):#对定义的处理
            #若为全局变量（直接从属Module的定义式）作为根节点存储
            if parent.type=="Module" and connect_type=="direct_belong_module":
                new_point = CodeEntity(self.path, "global_Module", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.targets[0].id, parent, connect_type=connect_type, id=len(self.type31))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                self.type31.append(new_point)
            elif (parent.type=="class" or parent.type=="function_init")  and connect_type=="belong":
                new_point = CodeEntity(self.path, "global_Class", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.targets[0].id, parent, connect_type=connect_type, id=len(self.type32))
                
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                self.type32.append(new_point)
            else:
                new_point = CodeEntity(self.path, "local", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.targets[0].id, parent, connect_type=connect_type, id=len(self.type5))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.set_def_id(self.get_pid(new_point))
                self.type5.append(new_point)
        elif isinstance(node.targets[0], ast.Attribute):
            self._analyze_attribute(node.targets[0], parent=parent, connect_type="assign_target")
        self._analyze_node(node.value, parent=parent, connect_type="assign_value")
            
    def _analyze_augassign(self, node, parent=None, connect_type="belong"):
        #print("AugAssign:", node.col_offset,node.end_col_offset)
        self._analyze_node(node.target, parent=parent, connect_type=connect_type)
        self._analyze_node(node.value, parent=parent, connect_type=connect_type)

    def _analyze_annassign(self, node, parent=None, connect_type="belong"):
        #print("AnnAssign:", node.col_offset,node.end_col_offset)
        if isinstance(node.target, ast.Name):#对定义的处理
            #若为全局变量（直接从属Module的定义式）作为根节点存储
            if parent.type=="Module" and connect_type=="direct_belong_module":
                new_point = CodeEntity(self.path, "global_Module", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.target.id, parent, connect_type=connect_type, id=len(self.type31))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                self.type31.append(new_point)
            elif (parent.type=="class" or parent.type=="function_init")  and connect_type=="belong":
                new_point = CodeEntity(self.path, "global_Class", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.target.id, parent, connect_type=connect_type, id=len(self.type32))
                
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                self.type32.append(new_point)
            else:
                new_point = CodeEntity(self.path, "local", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.target.id, parent, connect_type=connect_type, id=len(self.type5))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.set_def_id(self.get_pid(new_point))
                self.type5.append(new_point)
        elif isinstance(node.target, ast.Attribute):
            self._analyze_attribute(node.target, parent=parent, connect_type="assign_target")
        if hasattr(node, "value"):
            self._analyze_node(node.value, parent=parent, connect_type="assign_value")

    def _analyze_starred(self, node, parent=None, connect_type="belong"):
        #print("Star:", node.col_offset,node.end_col_offset)
        if isinstance(node.value, ast.Name):#对定义的处理
            #若为全局变量（直接从属Module的定义式）作为根节点存储
            if parent.type=="Module" and connect_type=="direct_belong_module":
                new_point = CodeEntity(self.path, "global_Module", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.value.id, parent, connect_type=connect_type, id=len(self.type31))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                self.type31.append(new_point)
            elif (parent.type=="class" or parent.type=="function_init")  and connect_type=="belong":
                new_point = CodeEntity(self.path, "global_Class", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.value.id, parent, connect_type=connect_type, id=len(self.type32))
                
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                self.type32.append(new_point)
            else:
                new_point = CodeEntity(self.path, "local", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.value.id, parent, connect_type=connect_type, id=len(self.type5))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.set_def_id(self.get_pid(new_point))
                self.type5.append(new_point)
        elif isinstance(node.value, ast.Attribute):
            self._analyze_attribute(node.value, parent=parent, connect_type="assign_target")

# In[12]: 循环与条件判定
    def _analyze_for(self, node, parent=None, connect_type="belong"):
        #print("For:", node.col_offset,node.end_col_offset)
        if parent.type == "class" or parent.type == "Module":
            new_point = CodeEntity(self.path, "For", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "for"+parent.type, parent, connect_type=connect_type, id=len(self.type4))
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            self.type4.append(new_point)
        else:
            new_point = CodeEntity(self.path, "For", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "for"+parent.type, parent, connect_type=connect_type, id=len(self.type5))
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            new_point.set_def_id(self.get_pid(new_point))
            self.type5.append(new_point)
        for n in node.body:
            self._analyze_node(n, parent=parent, connect_type="for_body")
        self._analyze_node(node.iter, parent=parent, connect_type="for_condition")
    
    def _analyze_asyncfor(self, node, parent=None, connect_type="belong"):
        #print("AsyncFor:", node.col_offset,node.end_col_offset)
        if parent.type == "class" or parent.type == "Module":
                new_point = CodeEntity(self.path, "asyncFor", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "asyncfor", parent, connect_type=connect_type, id=len(self.type4))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.show_all()
                self.type4.append(new_point)
        else:
                new_point = CodeEntity(self.path, "asyncFor", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "asyncfor", parent, connect_type=connect_type, id=len(self.type5))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.set_def_id(self.get_pid(new_point))
                self.type5.append(new_point)
        for n in node.body:
            self._analyze_node(n, parent=parent, connect_type="for_body")
        self._analyze_node(node.iter, parent=parent, connect_type="for_condition")

    def _analyze_while(self, node, parent=None, connect_type="belong"):
        #print("While:", node.col_offset,node.end_col_offset)
        if parent.type == "class" or parent.type == "Module":
                new_point = CodeEntity(self.path, "while", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "while"+parent.type, parent, connect_type=connect_type, id=len(self.type4))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.show_all()
                self.type4.append(new_point)
        else:
            new_point = CodeEntity(self.path, "while", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "while"+parent.type, parent, connect_type=connect_type, id=len(self.type5))
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            new_point.set_def_id(self.get_pid(new_point))
            self.type5.append(new_point)
        self._analyze_node(node.test, parent=parent, connect_type="while")

    def _analyze_if(self, node, parent=None, connect_type="belong"):
        #print("If:", node.col_offset,node.end_col_offset)
        #ignore test condition
        #self._analyze_node(node.test, parent=parent, connect_type=connect_type)
        if parent.type == "class" or parent.type == "Module":
                new_point = CodeEntity(self.path, "if", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "if"+parent.type, parent, connect_type=connect_type, id=len(self.type4))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.show_all()
                self.type4.append(new_point)
        else:
            new_point = CodeEntity(self.path, "if", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "if"+parent.type, parent, connect_type=connect_type, id=len(self.type5))
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            new_point.set_def_id(self.get_pid(new_point))
            self.type5.append(new_point)
        for child in node.body:
            self._analyze_node(child, parent=parent, connect_type=connect_type)
        if hasattr(node, "orelse"):
            for child in node.orelse:
                self._analyze_node(child, parent=parent, connect_type=connect_type)

    def _analyze_with(self, node, parent=None, connect_type="belong"):
        #print("With:", node.col_offset,node.end_col_offset)
        if parent.type == "class" or parent.type == "Module":
                new_point = CodeEntity(self.path, "with", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "with"+parent.type, parent, connect_type=connect_type, id=len(self.type4))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.show_all()
                self.type4.append(new_point)
        else:
            new_point = CodeEntity(self.path, "with", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "with"+parent.type, parent, connect_type=connect_type, id=len(self.type5))
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            new_point.set_def_id(self.get_pid(new_point))
            self.type5.append(new_point)
        for item in node.items:
            self._analyze_node(item.context_expr, parent=parent, connect_type=connect_type)

    def _analyze_asyncwith(self, node, parent=None, connect_type="belong"):
        #print("AsyncWith:", node.col_offset,node.end_col_offset)
        if parent.type == "class" or parent.type == "Module":
                new_point = CodeEntity(self.path, "asyncwith", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "asyncwith", parent, connect_type=connect_type, id=len(self.type4))
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
                new_point.show_all()
                self.type4.append(new_point)
        else:
            new_point = CodeEntity(self.path, "asyncwith", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, "asyncwith"+parent.type, parent, connect_type=connect_type, id=len(self.type5))
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            new_point.set_def_id(self.get_pid(new_point))
            self.type5.append(new_point)
        
        for item in node.body:
            self._analyze_node(item, parent=parent, connect_type=connect_type)
        for item in node.items:
            self._analyze_node(item.context_expr, parent=parent, connect_type=connect_type)
        
# In[13]: match raise 等（无关紧要）
    def _analyze_match(self, node, parent=None, connect_type="belong"):
        #print("Match:", node.col_offset,node.end_col_offset)
        new_point = CodeEntity(self.path, "match", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, "match", parent, connect_type=connect_type)
        new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
        self.points.append(new_point)

    def _analyze_raise(self, node, parent=None, connect_type="belong"):
        return 

    def _analyze_try(self, node, parent=None, connect_type="belong"):
        #print("Try:", node.col_offset,node.end_col_offset)
        for child in node.body:
            self._analyze_node(child, parent=parent, connect_type=connect_type)

    def _analyze_try_star(self, node, parent=None, connect_type="belong"):
        #print("TryStar:", node.col_offset,node.end_col_offset)
        return 

    def _analyze_assert(self, node, parent=None, connect_type="belong"):
        #print("Assert:", node.col_offset,node.end_col_offset)   
        return

# In[14]: import 
    def delete_last_dict(self,path):
        result = path.rsplit('/', 1)[0] + '/'
        return result

    def get_parent_path(self, path, level):
        result = path
        for _ in range(level):
            result = os.path.dirname(result)
        return result

    def _analyze_import(self, node, parent=None, connect_type="belong"):
        #print("Import:", node.col_offset,node.end_col_offset)
        for alias in node.names:
            asname=alias.name
            if hasattr(alias,"asname"):
                asname = alias.asname
            new_import = import_class(None, self.path, alias.name, node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, asname)
            self.imports.append(new_import)
    
    def _analyze_importfrom(self, node, parent=None, connect_type="belong"):
        abs_path = ""
        if hasattr(node, "level") and node.level > 0:#若是相对导入
            abs_path=self.get_parent_path(self.path, node.level)
        if hasattr(node, "module") and node.module != None:
            if abs_path == "":
                abs_path = node.module
            else:
                abs_path += "\\"+node.module
        for alias in node.names:
            asname=alias.name
            if hasattr(alias,"asname"):
                asname = alias.asname
            
            new_import = import_class(alias.name, self.path, abs_path, node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, asname)
            self.imports.append(new_import)

# In[15]: 实体类型
    def _analyze_global(self, node, parent=None, connect_type="belong"):
        #print("Global:", node.col_offset,node.end_col_offset)
        for name in node.names:
            new_point = CodeEntity(self.path, "global", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, name, self.points[0], connect_type=connect_type, id = len(self.type31))
            self.type31.append(new_point)#全局变量作为根节点插入

    def _analyze_nonlocal(self, node, parent=None, connect_type="belong"):
        #print("Nonlocal:", node.col_offset,node.end_col_offset)
        for name in node.names:
            new_point = CodeEntity(self.path, "nonlocal", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, name, parent.parent, connect_type=connect_type)
            if parent.parent.type == "Module":
                new_point.set_id(len(self.type31))
                self.type31.append(new_point)
            elif parent.parent.type == "class":
                new_point.set_id(len(self.type32))
                self.type32.append(new_point)
            else:
                new_point.set_id(len(self.type5))
                self.type5.append(new_point)

    def _analyze_expr(self, node, parent=None, connect_type="belong"):
        #print("Expr:", node.col_offset, node.end_col_offset)
        self._analyze_node(node.value, parent, connect_type)

    def _analyze_subscript(self, node, parent=None, connect_type="belong"):
        #print("Subscript:", node.col_offset,node.end_col_offset)
        new_point = CodeEntity(self.path, "subscript", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, None, parent, connect_type=connect_type)
        new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
        self.points.append(new_point)

    def _analyze_name(self, node, parent=None, connect_type=None):
        #print("Name:",node.id, node.col_offset,node.end_col_offset)
        new_point = CodeEntity(self.path, "name", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, node.id, parent, connect_type=len(self.type5))
        if parent.type == "Module":
            new_point.set_def_id(self.get_pid(new_point))
            new_point.set_id(len(self.type31))
            self.type31.append(new_point)
        elif parent.type=="class" or parent.type=="function_init":# or parent.type=="function":
            new_point.set_def_id(self.get_pid(new_point))
            new_point.set_id(len(self.type32))
            self.type32.append(new_point)
        else:
            new_point.set_def_id(self.get_pid(new_point))
            new_point.set_id(len(self.type5))
            self.type5.append(new_point)

    def _analyze_list(self, node, parent=None, connect_type="belong"):
        #print("List:", node.col_offset,node.end_col_offset)
        for item in node.elts:
            self._analyze_node(item, parent, connect_type)

    def _analyze_tuple(self, node, parent=None, connect_type="belong"):    
        #print("Tuple:", node.col_offset,node.end_col_offset)
        for item in node.elts:
            self._analyze_node(item, parent, connect_type)

# In[ ]: 调用
    def _analyze_attribute(self, node, parent=None, connect_type="belong"):
        #print("Attribute:", node.col_offset, node.end_col_offset)
        if isinstance(node.value, ast.Name):
            if node.value.id == "self":#这里取self后的属性
                new_point = CodeEntity(self.path, "attribute_self", node.value.end_lineno+1, node.end_lineno, node.value.end_col_offset+1,
                                    node.end_col_offset, node.attr, parent, connect_type=connect_type)
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            else :
                new_point = CodeEntity(self.path, "attribute", node.lineno, node.end_lineno, node.col_offset,
                                    node.end_col_offset, node.value.id, parent, connect_type=connect_type)
                new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
        else :
            self._analyze_node(node.value, parent, connect_type)
            return 
        if parent.type == "Module":
            if connect_type=="assign_target":
                new_point.set_id(len(self.type31))
                self.type31.append(new_point)
            else:
                new_point.set_id(len(self.type4))
                self.type4.append(new_point)
        elif (parent.type=="class" or parent.type=="function_init"):
            if connect_type == "assign_target":
                new_point.set_id(len(self.type32))
                self.type32.append(new_point)
            else:
                new_point.set_id(len(self.type4))
                self.type4.append(new_point)
        elif connect_type == "need" or connect_type == "assign_target":
            new_point.set_id(len(self.type5))
            new_point.set_def_id(self.get_pid(new_point))
            self.type5.append(new_point)

    def _analyze_compare(self, node, parent=None, connect_type="belong"):
        #print("Compare:", node.col_offset,node.end_col_offset)
        self._analyze_node(node.left, parent=parent)
        for op, comparator in zip(node.ops, node.comparators):
            self._analyze_node(comparator, parent=parent, connect_type=op)

    def _analyze_call(self, node, parent=None, connect_type="belong"):
        #print("Call:", node.col_offset,node.end_col_offset)
        if isinstance(node.func, ast.Name):
            name= node.func.id
            if name in function_name_do_not_need_analyze:
                return
            new_point = CodeEntity(self.path, "call", node.lineno, node.end_lineno, node.col_offset, node.end_col_offset, name, parent, connect_type=connect_type)
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            self.need_deal.append(new_point)
        elif isinstance(node.func, ast.Attribute):
            name=node.func.attr
            if name in function_name_do_not_need_analyze:
                return
            new_point = CodeEntity(self.path, "call", node.func.value.end_lineno, node.func.end_lineno, node.func.value.end_col_offset, node.func.end_col_offset, name, parent, connect_type=connect_type)
            new_point.set_source_code(self.read_range_from_string(node.lineno, node.col_offset+1, node.end_lineno, node.end_col_offset))
            self.need_deal.append(new_point)
        for arg in node.args:
            self._analyze_node(arg, parent, "arg")

    def _analyze_formattedvalue(self, node, parent=None, connect_type="belong"):
        #print("FormattedValue:", node.col_offset,node.end_col_offset)
        self._analyze_node(node.value, parent, connect_type=connect_type)
    
    def _analyze_interpolation(self, node, parent=None, connect_type="belong"):
        #print("Interpolation:", node.col_offset,node.end_col_offset)
        self._analyze_node(node.value, parent=parent, connect_type=connect_type)

    def _analyze_joinedstr(self, node, parent=None, connect_type="belong"):
        #print("JoinedStr:", node.col_offset,node.end_col_offset)
        for value in node.values:
            self._analyze_node(value, parent=parent, connect_type=connect_type)

    def _analyze_constant(self, node, parent=None, connect_type="belong"):
        #print("Constant:",node.value, node.col_offset,node.end_col_offset)
        return

# In[ ]: 运算操作
    def _analyze_binop2(self, node, parent=None, connect_type="belong"):
        #print("BinOp:", node.col_offset,node.end_col_offset)
        self._analyze_node(node.left, parent=parent, connect_type=connect_type)
        self._analyze_node(node.right, parent=parent, connect_type=connect_type)

    def _analyze_unaryop2(self, node, parent=None, connect_type="belong"):
        #print("UnaryOp:", node.col_offset,node.end_col_offset)
        self._analyze_node(node.operand, parent=parent, connect_type=connect_type)

    def _analyze_boolop2(self, node, parent=None, connect_type="belong"):
        #print("BoolOp:", node.col_offset,node.end_col_offset)
        for value in node.values:
            self._analyze_node(value, parent=parent, connect_type=connect_type)
# In[ ]: 运算操作符
    def _get_operator_symbol(self, op_node):
        operator_map = {
            ast.Add: '+',
            ast.Sub: '-',
            ast.Mult: '*',
            ast.Div: '/',
            ast.FloorDiv: '//',
            ast.Mod: '%',
            ast.Pow: '**',
            ast.LShift: '<<',
            ast.RShift: '>>',
            ast.BitOr: '|',
            ast.BitXor: '^',
            ast.BitAnd: '&',
            ast.MatMult: '@'
        }
        
        for op_type, symbol in operator_map.items():
            if isinstance(op_node, op_type):
                return symbol
        return 'unknown_operator'
    
    def _get_unary_operator_symbol(self, op_node):
        operator_map = {
            ast.UAdd: '+',
            ast.USub: '-',
            ast.Not: 'not',
            ast.Invert: '~'
        }
        
        for op_type, symbol in operator_map.items():
            if isinstance(op_node, op_type):
                return symbol
        return 'unknown_unary_operator'
    
    def _get_compare_operator_symbol(self, op_node):
        operator_map = {
            ast.Eq: '==',
            ast.NotEq: '!=',
            ast.Lt: '<',
            ast.LtE: '<=',
            ast.Gt: '>',
            ast.GtE: '>=',
            ast.Is: 'is',
            ast.IsNot: 'is not',
            ast.In: 'in',
            ast.NotIn: 'not in'
        }
        
        for op_type, symbol in operator_map.items():
            if isinstance(op_node, op_type):
                return symbol
        return 'unknown_comparison_operator'
    
    def _get_bool_operator_symbol(self, op_node):
        operator_map = {
            ast.And: 'and',
            ast.Or: 'or'
        }
        
        for op_type, symbol in operator_map.items():
            if isinstance(op_node, op_type):
                return symbol
        return 'unknown_boolean_operator'

# In[ ]:
    def get_tree(self):
        print("-"*80)
        print("get tree:")
        print(ast.dump(self.tree))
        print("-"*80)
    
    def set_roots_call_range(self):
        #print("finding")
        for root in self.points:
            #root.show_all()
            for record in self.definations:
                if root.start_line-1==record['range']['start']['line'] and root.end_line-1==record['range']['end']['line']\
                    and  root.start_col==record['range']['start']['character'] and root.end_col==record['range']['end']['character']:
                    #print("find root!!!")
                    root.defination_range={"start_line":record['selectionRange']['start']['line'],"end_line":record['selectionRange']['end']['line'],\
                                        "start_col":record['selectionRange']['start']['character'],"end_col":record['selectionRange']['end']['character']}
                    break

    def get_points(self):
        return self.points
    
    def get_need(self):
        return self.need_deal

    def get_class_inherit(self):
        return self.class_inherit

def get_file_content(abs_path):
    f = open(abs_path, 'r', encoding='utf-8-sig')  
    content = f.read()
    f.close()
    return content
if __name__ == '__main__':
    root = 'C:/Users/86151/Desktop/dp/python-analysis/test_codes'
    file = 'test1.py'
    content = get_file_content(root+'/'+file)
    tb = Treebuilder(root+'/', file)
    tb.build_tree(content)
    print("++++++++++++++++++++type31++++++++++++++++++++++++++++++++++++++++")
    for root in tb.type31:
        root.show_all()
    print("++++++++++++++++++++type32++++++++++++++++++++++++++++++++++++++++")
    for root in tb.type32:
        root.show_all()
    print("++++++++++++++++++++type4++++++++++++++++++++++++++++++++++++++++")
    for root in tb.type4:
        root.show_all()
    print("++++++++++++++++++++type5++++++++++++++++++++++++++++++++++++++++")
    for root in tb.type5:
        root.show_all()
