from file_read import FileRangeReader

class CodeEntity:
    def __init__(self, file_path, type, start_line, end_line, start_col, end_col, name, parent, connect_type="belong", id=None):
        self.id=id
        self.file_path=file_path
        self.type=type
        self.start_line=start_line
        self.end_line=end_line
        self.start_col=start_col
        self.end_col=end_col
        self.name=name
        self.parent=parent
        self.parent_id=parent.id if parent else -1
        self.def_id = None
        self.connect_type=connect_type
        self.children=[]
        self.need=[]
        self.source_code=""
        self.defination_range=None
        self.defination_id=-2
        self.defination_file_path=None
        self.call_to=None
        self.call_type=None

    def show_all(self):
        print("="*50)
        print("name: ", self.name, " file_path: ", self.file_path, " type: ", self.type)
        print("start_line: ", self.start_line, " end_line: ", self.end_line, " start_col: ", self.start_col, " end_col: ", self.end_col)

    def set_name(self, name):
        self.name=name
        
    def set_id(self, id):
        self.id=id

    def set_def_id(self, def_id):
        self.def_id=def_id

    def set_defination_range(self, range):
        self.defination_range=range

    def set_call_to(self, call_to, call_type="call"):
        self.call_to=call_to
        self.call_type=call_type

    def set_source_code(self, source_code):
        self.source_code=source_code

    def add_child(self, child):
        self.children.append(child)

    def add_need(self, need):
        self.need.append(need)
    
class import_class():
    def __init__(self, name, file_path, import_path, start_line, start_col, end_line, end_col,as_name=None):
        self.name = name
        self.file_path = file_path
        self.import_path = import_path
        self.start_line = start_line
        self.start_col = start_col
        self.end_line = end_line
        self.end_col = end_col
        self.as_name = as_name

    def show(self):
        print("import_class: ")
        print(self.name,self.file_path,self.import_path,self.start_line,self.start_col,self.end_line,self.end_col,self.as_name)