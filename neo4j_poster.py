from neo4j import GraphDatabase
import json
import LLM
from code_entity import CodeEntity

# 基础设定
uri = "bolt://localhost:7687"
user = "neo4j"
password = "Liu040820"

class Neo4jPoster:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        #self.clear_all()
        self.LLM = LLM.zhipuCaller()
        self.recorder = []
        self.file_recorder = []

    def close(self):
        self.driver.close()

    def clear_all(self):
        query="""
        MATCH (n)
        DETACH DELETE n;
        """
        with self.driver.session() as session:
            session.run(query)

    def parse(self, nodes):
        for node in nodes:
            self.push_up_original_node(node)
        for node in nodes:
            self.connect_to_parent(node)
            self.connect_to_call(node)

    def final_parse(self):
        self.import_connect()
        self.import_clear()
        self.class_define()
        self.func_call()
        self.top_connect()
        self.top_delete()
        self.link_class()
        self.top_delete()
        self.direct_call()
        self.link_function()
        self.delete_false_need()
        self.assign_call2direct_call
        self.delete_assign()

    def push_up_nodes(self, nodes, type, fid):
        for node in nodes:
            if type==31:
                query = """
                CREATE (p:type31{id:$id, pid:$pid, name:$name, type:$type, fid:$path, 
                    start_line:$sl, start_col:$sc, end_line:$el, end_col:$ec})
                    """
                with self.driver.session() as session:
                    session.run(query,id=str(node.id), pid=str(node.parent_id), name=node.name, type=node.type, path=str(fid), sl=node.start_line, sc=node.start_col, el=node.end_line, ec=node.end_col)
            elif type==32:
                query = """
                CREATE (p:type32{id:$id, pid:$pid, name:$name, type:$type, fid:$path,
                    start_line:$sl, start_col:$sc, end_line:$el, end_col:$ec})
                    """
                with self.driver.session() as session:
                    session.run(query,id=str(node.id), pid=str(node.parent_id), name=node.name, type=node.type, path=str(fid), sl=node.start_line, sc=node.start_col, el=node.end_line, ec=node.end_col)
            elif type==4:
                query = """
                CREATE (p:type4{id:$id, pid:$pid, name:$name, type:$type, fid:$path,
                    start_line:$sl, start_col:$sc, end_line:$el, end_col:$ec})
                    """
                with self.driver.session() as session:
                    session.run(query,id=str(node.id), pid=str(node.parent_id), name=node.name, type=node.type, path=str(fid), sl=node.start_line, sc=node.start_col, el=node.end_line, ec=node.end_col)
            elif type==5:
                query = """
                CREATE (p:type5{id:$id, pid:$pid, name:$name, type:$type, fid:$path,
                    start_line:$sl, start_col:$sc, end_line:$el, end_col:$ec, defid:$defid})
                    """
                with self.driver.session() as session:
                    session.run(query,id=str(node.id), pid=str(node.parent_id), name=node.name, type=node.type, path=str(fid), sl=node.start_line, sc=node.start_col, el=node.end_line, ec=node.end_col, defid=str(node.def_id))
        for node in nodes:
            self.connect_to_parent(node)

    def push_decorator_list(self, decorator_list, fid):
        for node in decorator_list:
            query = """
            CREATE (p:decorator{id:$id, pid:$pid, name:$name, type:$type, fid:$path})
                """
            with self.driver.session() as session:
                session.run(query,id=str(node.id), pid=str(node.parent_id), name=node.name, type=node.type, path=str(fid))

    def push_up_original_node(self, node:CodeEntity):
        if node.type=="call":
            need="need_sth"
        elif node.type=="importfrom":
            need=node.need[0]
        else:
            need="need_nothing"
        node_type="original_node"
        if node.type=="Module":
            node_type="file"
        elif node.type=="class":
            node_type="class"
        elif node.type=="function":
            node_type="function"
        query = """
        CREATE (p:%s{name:$name, type:$type, path:$path, 
            start_line:$sl, start_col:$sc, end_line:$el, end_col:$ec, need:$need})
        """%node_type
        with self.driver.session() as session:
            session.run(query,name=node.name, type=node.type, path=node.file_path,\
                        sl=node.start_line, sc=node.start_col,\
                        el=node.end_line, ec=node.end_col, need=need)
    
    def connect_to_parent(self, child:CodeEntity):
        if child.parent is not None:
            p=child.parent
            query = """
                MATCH (a{path:$path, start_line:$sl, start_col:$sc, end_line:$el, end_col:$ec, type:$type}),
                  (b{path:$ppath, start_line:$psl, start_col:$psc, end_line:$pel, end_col:$pec, type:$ptype})
                MERGE (a)-[r:belong_to]->(b)"""
            with self.driver.session() as session:
                session.run(query, path=child.file_path, sl=child.start_line, sc=child.start_col,\
                            el=child.end_line, ec=child.end_col, type=child.type,\
                            ppath=p.file_path, psl=p.start_line, psc=p.start_col,\
                            pel=p.end_line, pec=p.end_col, ptype=p.type)

    def connect_to_call(self, call:CodeEntity):
        if call.call_to is not None:
            p=call.call_to
            query = """
                MATCH (a{path:$path, start_line:$sl, start_col:$sc, end_line:$el, end_col:$ec, type:$type}),
                  (b{path:$ppath, start_line:$psl, start_col:$psc, end_line:$pel, end_col:$pec, type:$ptype})
                MERGE (a)-[r:%s]->(b)"""%call.call_type
            with self.driver.session() as session:
                session.run(query, path=call.file_path, sl=call.start_line, sc=call.start_col,\
                            el=call.end_line, ec=call.end_col, type=call.type,\
                            ppath=p.file_path, psl=p.start_line, psc=p.start_col,\
                            pel=p.end_line, pec=p.end_col, ptype=p.type)

    def import_from_connect(self, import_froms, import_dir):
        for import_from in import_froms:
            query = """Match (n:root{type:"Module",file_id:$f}), 
            (m:root{type:"Module",file_id:$to})--(k{name:$name})
            Merge (k)-[r:import_from]->(n)"""
            if import_from[2] == "*":
                query="""Match (n:root{type:"Module",file_id:$f}), 
            (m:root{type:"Module",file_id:$to})--(k)
            Merge (k)-[r:import_*_from]->(n)"""
            with self.driver.session() as session:
                session.run(query, f=str(import_from[0]), to=str(import_from[1]), name=import_from[2])
        for dir in import_dir:
            query = """Match (n:root{type:"Module",file_id:$f}), 
            (m:Directory{id:$to})--(k{name:$name})
            Merge (k)-[r:import_from_d]->(n)"""
            with self.driver.session() as session:
                session.run(query, f=str(dir[0]), to=str(dir[1]), name=dir[2])

    def import_connect(self, imports):
        for import_ in imports:
            query = """MATCH (a:root{type:"Module",file_id:$f}), 
            (b:root{type:"Module",file_id:$to})
            Merge (b)-[r:import]->(a)"""
            with self.driver.session() as session:
                session.run(query, f=str(import_[0]), to=str(import_[1]))
    def import_clear(self):
        query = """MATCH (n:original_node{type:"importfrom"})-[r:belong]->(m) 
        DELETE r
        DELETE n"""
        query2 = """MATCH(n:original_node{type:"import"})-[r:belong]->(m) 
        DELETE r
        DELETE n"""
        with self.driver.session() as session:
            session.run(query)
            session.run(query2)
    
    def class_define(self):
        query = """Match (n:original_node{need:"need_sth", type:"call"})-[:assign_value]->() 
        Match (m:file{type:"Module"})--(k{type:"class"}) where m.path=n.path and k.name=n.name 
        Merge (n)-[:class_define]->(k)"""
        with self.driver.session() as session:
            session.run(query)
    def func_call(self):
        query = """Match (n:original_node{need:"need_sth", type:"call"})-[:assign_value]->() 
        Match (m:file{type:"Module"})--(k{type:"function"}) where m.path=n.path and k.name=n.name 
        Merge (n)-[:function_call]->(k)"""
        with self.driver.session() as session:
            session.run(query)

    def top_connect(self):
        query2function = '''MATCH (n:original_node{type:"name"})
        WHERE NOT ()-->(n) and not (n)-[:call]->() and (n)-[:need]->()
        MATCH (m:file{type:"Module"})--(k{type:"function" })
        WHERE m.path=n.path and k.name=n.name 
        Merge (n)-[:call]->(k)'''
        query2class = '''MATCH (n:original_node{type:"name"})
        WHERE NOT ()-->(n) and not (n)-[:call]->() and (n)-[:need]->()
        MATCH (m:file{type:"Module"})--(k)
        WHERE m.path=n.path and k.name=n.name and k.type="assign"
        Merge (n)-[:call]->(k)'''#尖端节点的链接
        with self.driver.session() as session:
            session.run(query2function)
            session.run(query2class)

    def top_delete(self):
        query = '''MATCH (n)-[rc:call]->(nc)
        MATCH (n)-[rn:need]->(nn)
        MATCH (n)-[r]-()
        MERGE (nc)-[:link]->(nn)
        delete r
        delete n'''#call need ->link
        with self.driver.session() as session:
            session.run(query)

    def link_class(self):
        query = """MATCH (m)-[r:link]->(n) 
            MATCH (m)-[:assign_value]-(k)
            MATCH (k)-[:class_define]->(cl)
            MATCH (f)-[:belong]->(cl)
            WHERE f.name=n.name
            MERGE (n)-[:call]->(f)
            DELETE r"""
        with self.driver.session() as session:
            session.run(query)

    def direct_call(self):
        query = '''Match (s)-[rl:link]->(m{name:"call"})
            Match (m)-[rb:belong]->(t)
            Merge (s)-[:direct_call]->(t)
            delete rl,rb
            delete m'''
        with self.driver.session() as session:
            session.run(query)

    def link_function(self):
        query = """Match (n)-[rl:link]->(m{name:"call",type:"call"})
            Match (m)-[rav:assign_value]->(a)
            where COUNT{(m)--()}=2
            Merge (a)-[:assign_call]->(n)
            Delete rl,rav
            Delete m """
        with self.driver.session() as session:
            session.run(query)

    def delete_false_need(self):
        query = """Match (n)-[:need]-(m)
                match (n)-[r]-()
                match (m)-[rm]-()
                delete r,rm
                delete n,m"""
        with self.driver.session() as session:
            session.run(query)

    def assign_call2direct_call(self):
        query = """Match (n:original_node{type:"assign"})-[ac:assign_call]->(f:function)
            Match (n)-[b:belong]->(m)
            merge (m)-[:direct_call]->(f)
            delete ac,b
            """
        with self.driver.session() as session:
            session.run(query)

    def delete_assign(self):
        query = """Match (n:original_node{type:"assign"})
                where not exists{()-->(n)}
                Match (n)-[r]-()
                delete r
                delete n"""
        with self.driver.session() as session:
            session.run(query)

    def post_root_file(self, file_path):
        query = f"LOAD CSV WITH HEADERS FROM 'file:///{file_path}' AS row " +\
            "CREATE (p:root {"+\
            "id: row.id,"+\
            "name: row.name,"+\
            "type: row.type,"+\
            "parent_id: row.parent_id,"+\
            "file_id: row.file_id,"+\
            "start_line: row.start_line,"+\
            "end_line: row.end_line,"+\
            "start_col: row.start_col,"+\
            "end_col: row.end_col,"+\
            "source_code: row.source_code,"+\
            "LLM_discerption: row.LLM_return});"
        with self.driver.session() as session:
            session.run(query)
    def post_node_file(self, file_path):
        query = f"LOAD CSV WITH HEADERS FROM 'file:///{file_path}' AS row " +\
            "CREATE (p:node {"+\
            "id: row.id,"+\
            "name: row.name,"+\
            "parent_id: row.parent_id,"+\
            "file_id: row.file_id});"
        with self.driver.session() as session:
            session.run(query)
    def post_link_file(self, file_path):
        query = f"LOAD CSV WITH HEADERS FROM 'file:///{file_path}' AS row " +\
            "Match (n:root {id: row.target, file_id: row.target_file}), (m:node {id: row.source, file_id: row.source_file}) "+\
            "MERGE (m)-[r:defination]->(n)"
        with self.driver.session() as session:
            session.run(query)

    def link_all_type(self):
        query = """match (n:type31) Match(m:root) 
                where m.id=n.pid and m.file_id=n.fid 
                merge (n)-[r:belong_to]->(m)"""
        with self.driver.session() as session:
            session.run(query)
        query = """match (n:type32) Match(m:root) 
                where m.id=n.pid and m.file_id=n.fid 
                merge (n)-[r:belong_to]->(m)"""
        with self.driver.session() as session:
            session.run(query)
        query = """match (n:type4) Match(m:root) 
                where m.id=n.pid and m.file_id=n.fid 
                merge (n)-[r:belong_to]->(m)"""
        with self.driver.session() as session:
            session.run(query)
        query = """match (n:type5) Match(m:root) 
                where m.id=n.pid and m.file_id=n.fid 
                merge (n)-[r:belong_to]->(m)"""
        with self.driver.session() as session:
            session.run(query)
    def link_decorator(self):
        query1 = """match (n:decorator) Match(m:root) 
                where m.id=n.pid and m.file_id=n.fid 
                merge (n)-[r:belong_to_decorator]->(m)"""
        query2 = """match (n:decorator) Match(m:root)--(k:root{type:"function"}) 
                where m.id="0" and k.name = n.name 
                merge (n)-[r:decorator_call]->(k)"""
        with self.driver.session() as session:
            session.run(query1)
            session.run(query2)
    def link_parent(self):
        query = f"Match (n:root), (m) "+\
            "WHERE n.file_id = m.file_id "+\
            "and n.id = m.parent_id "+\
            "MERGE (m)-[r:belong]->(n)"
        with self.driver.session() as session:
            session.run(query)

    def post_all_file(self, num):
        for i in range(num):
            self.post_root_file(f"root/root{i}.csv")
            self.post_node_file(f"node/node{i}.csv")
        for i in range(num):
            self.post_link_file(f"link/link{i}.csv")
        self.link_parent()

    def var_def_link(self):
        query = """Match (n:type5),(k)-[:belong_to]->(m:root) where n.fid=m.file_id and n.defid=m.id and n.name=k.name merge (n)-[:var_call]->(k)"""
        query2 ="""Match (n:type5),(k)-[:belong_to]->(m:root) where n.fid=m.file_id and m.id="0" and n.name=k.name merge (n)-[:var_call]->(k)"""
        with self.driver.session() as session:
            session.run(query)
            session.run(query2)

    def post_dir(self, dirs):
        for dir in dirs.values():
            query = "CREATE (p:Directory {"+\
            "id: $id,"+\
            "name: $name,"+\
            "pid: $pid})"
            with self.driver.session() as session:
                session.run(query, id=str(dir.id), name=dir.name, pid=str(dir.parent.id) if dir.parent else "-1")
        query1 = """MATCH (n:Directory), (m:Directory) WHERE n.id=m.pid Merge (m)-[:dir_belong]->(n)"""
        query2 = """MATCH (n:root{id: "0"}), (m:Directory) WHERE n.end_line=m.id Merge (n)-[:dir_belong]->(m)"""
        with self.driver.session() as session:
            session.run(query1)
            session.run(query2)

    def final_deal(self, file_num, import_froms, import_tree, import_dir, dirs):
        self.post_all_file(file_num)
        self.link_all_type()
        self.link_decorator()
        self.post_dir(dirs)
        self.import_from_connect(import_froms,import_dir)
        self.import_connect(import_tree)
        self.var_def_link()


    def all_function_analysis(self):
        with self.driver.session() as session:
            result = session.run(
                "MATCH (n:root) WHERE n.source_code IS NOT NULL "
                "RETURN  n.file_id AS file_id, n.id AS node_id, n.source_code AS source_code"
            )
            call_list = [(record["file_id"], record["node_id"], record["source_code"]) 
                    for record in result]
            for call in call_list:
                self.LLM.get_ori_(call[2])
            
    def call_link(self):
        with self.driver.session() as session:
            session.run(
                """Match (n:node)-[r:defination]->(n1),(n)-[r2:belong]->(n2)
                    delete n,r,r2
                    merge (n2)-[:call]->(n1)"""
            )
    def module_analysis(self, file_path):
        if file_path in self.file_recorder:
            return
        else:
            self.file_recorder.append(file_path)
        with self.driver.session() as session:
            #获取源代码
            result0 = session.run("""MATCH (n:root{type:"Module"}) WHERE n.name = $file_path  
                RETURN  n.source_code AS sc""", file_path=file_path)
            file_srouce_code = [record["sc"]
                         for record in result0]
            #处理调用关系
            result = session.run(
                """MATCH (n:root{type:'Module'})-[r:call]->(m:root) WHERE n.name = $file_path  
                RETURN  m.file_id AS file_id, m.id AS node_id, m.name AS fname, m.LLM_discerption AS LLM_discerption""", file_path=file_path)
            call_list = [(record["file_id"], record["node_id"], record["fname"], record["LLM_discerption"]) 
                         for record in result]
            #分析全局信息
            prompt = "我们有如下代码片段，请分析代码的全局信息，并给出代码的LLM描述，不必分析函数和类定义的内容，代码片段如下：\n"+file_srouce_code[0]+"其中"
            for call in call_list:
                prompt += "函数"+call[2]+"具有如下功能："+call[3]
            global_message=self.LLM.get_response(prompt)
            session.run("""MATCH (n:root{type:"Module"}) WHERE n.name = $file_path  
                SET n.gm = $gm""", file_path=file_path, gm=global_message)
            #再处理从属关系
            result2 = session.run(
                """MATCH (m:root)-[r:belong]->(n:root{type:"Module"}) WHERE n.name = $file_path  
                RETURN  m.file_id AS file_id, m.id AS node_id, m.name AS fname, m.LLM_discerption AS LLM_discerption, m.type AS type""", file_path=file_path)
           
            belong_list = [(record["file_id"], record["node_id"], record["fname"], record["LLM_discerption"], record["type"]) 
                         for record in result2]
            #传入上层信息分析从属节点
            for belong in belong_list:
                print(belong)
                if belong[4] == "class":
                    self.class_analysis(belong[0], belong[1], global_message)
                elif belong[4] == "function":
                    self.function_analysis(belong[0], belong[1], global_message)
    
    def class_analysis(self, fid, id, global_message):
        print("class",fid, id)
        if (fid, id) in self.recorder:
            return
        else: 
            self.recorder.append((fid, id))
        with self.driver.session() as session:
            #获取源代码
            result0 = session.run("""MATCH (n:root{type:"class"}) WHERE n.file_id = $fid AND n.id = $id
                RETURN  n.source_code AS sc""", fid=fid, id=id)
            file_srouce_code = [record["sc"]
                         for record in result0]
            #处理调用关系
            result = session.run(
                """MATCH (n:root{type:'class'})-[r:call]->(m:root) WHERE n.file_id = $fid AND n.id = $id
                RETURN  m.file_id AS file_id, m.id AS node_id, m.name AS fname, m.LLM_discerption AS LLM_discerption""",fid=fid, id=id)
            call_list = [(record["file_id"], record["node_id"], record["fname"], record["LLM_discerption"]) 
                         for record in result]
            #分析全局信息
            prompt = "我们有如下代码片段，请分析这个类的全局信息，并给出代码的LLM描述，代码片段如下：\n"+file_srouce_code[0]+"其中"
            for call in call_list:
                prompt += "函数"+call[2]+"具有如下功能："+call[3]
            print(prompt)
            class_global_message=self.LLM.get_response(prompt)
            session.run("""MATCH (n:root{type:"class"}) WHERE n.file_id = $fid AND n.id = $id
                SET n.gm = $gm""", fid=fid, id=id, gm=class_global_message)
             #再处理从属关系
            result2 = session.run(
                """MATCH (m:root)-[r:belong]->(n:root{type:"class"}) WHERE n.file_id = $fid AND n.id = $id
                RETURN  m.file_id AS file_id, m.id AS node_id, m.name AS fname, m.LLM_discerption AS LLM_discerption, m.type AS type"""
                , fid=fid, id=id)
           
            belong_list = [(record["file_id"], record["node_id"], record["fname"], record["LLM_discerption"], record["type"]) 
                         for record in result2]
            #传入上层信息分析从属节点
            for belong in belong_list:
                if belong[4] == "function":
                    self.function_analysis(belong[0], belong[1], global_message, class_global_message)
    def function_analysis(self, fid, id, global_message, class_global_message=None):
        print("function",fid, id)
        if (fid,id) in self.recorder:
            return
        self.recorder.append((fid,id))
        with self.driver.session() as session:
            #获取源代码
            result0 = session.run("""MATCH (n:root{type:"function"}) WHERE n.file_id = $fid AND n.id = $id
                RETURN  n.source_code AS sc""", fid=fid, id=id)
            file_srouce_code = [record["sc"]
                         for record in result0]
            #处理调用关系
            result = session.run(
                """MATCH (m:root)-[r:call]->(n:root{type:'function'}) WHERE n.file_id = $fid AND n.id = $id
                RETURN  m.file_id AS file_id, m.id AS node_id, m.name AS fname, m.LLM_discerption AS LLM_discerption""",fid=fid, id=id)
            call_list = [(record["file_id"], record["node_id"], record["fname"], record["LLM_discerption"]) 
                         for record in result]
            #分析函数信息
            for call in call_list:
                self.function_analysis(call[0], call[1], global_message, class_global_message)
            result = session.run(
                """MATCH (m:root)-[r:call]->(n:root{type:'function'}) WHERE n.file_id = $fid AND n.id = $id
                RETURN  m.file_id AS file_id, m.id AS node_id, m.name AS fname, m.LLM_discerption AS LLM_discerption""",fid=fid, id=id)
            call_list = [(record["file_id"], record["node_id"], record["fname"], record["LLM_discerption"]) 
                         for record in result]
            #分析全局信息
            prompt = "我们有如下代码片段，请分析这个类的全局信息，并给出代码的LLM描述，代码片段如下：\n"+file_srouce_code[0]+"其中"
            for call in call_list:
                prompt += "函数"+call[2]+"具有如下功能："+call[3]
            prompt += "这个函数所在的文件具有以下全局信息，"+global_message
            print(prompt)
            LLM_discerption=self.LLM.get_response(prompt)
            session.run("""MATCH (n:root{type:"function"}) WHERE n.file_id = $fid AND n.id = $id
                SET n.LLM_discerption = $gm""", fid=fid, id=id, gm=LLM_discerption)
            

if __name__ == "__main__":
    neo4j_poster = Neo4jPoster(uri, user, password)
    neo4j_poster.call_link()
    neo4j_poster.module_analysis("ast_neo_main.py")