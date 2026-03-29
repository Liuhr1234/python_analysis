from neo4j import GraphDatabase
import json
from code_entity import CodeEntity

# 基础设定
uri = "bolt://localhost:7687"
user = "neo4j"
password = "Liu040820"

class Neo4jPoster:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.clear_all()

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
            "source_code: row.source_code});"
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
        self.post_dir(dirs)
        self.import_from_connect(import_froms,import_dir)
        self.import_connect(import_tree)
        self.var_def_link()
if __name__ == "__main__":
    neo4j_poster = Neo4jPoster(uri, user, password)
    neo4j_poster.clear_all()
    
    neo4j_poster.post_root_file("root/root0.csv")
    neo4j_poster.post_root_file("root/root1.csv")
    neo4j_poster.post_node_file("node/node0.csv")
    neo4j_poster.post_node_file("node/node1.csv")
    neo4j_poster.post_link_file("link/link0.csv")
    neo4j_poster.post_link_file("link/link1.csv")
    neo4j_poster.link_parent()