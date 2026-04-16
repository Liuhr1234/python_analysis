from ast_analyze import Treebuilder
from neo4j_poster import Neo4jPoster
import os
from loader import CodeEntityStorage
from code_entity import CodeEntity
#from sql import DatabaseManager
import time
uri = "bolt://localhost:7687"
user = "neo4j"
password = "Liu040820"
#aim_path = "C:/Users/86151/Desktop/dp/python-analysis/test_codes"
#aim_path = "C:/Users/86151/Desktop/dp/old_draft/mu_ast_neo4j"
#aim_path = "C:/Users/86151/Desktop/dp/multilspy-main/src"
#aim_path = "C:/Users/86151/Desktop/dp/old_version1"
aim_path = "C:/Users/86151/AppData/Local/Programs/pyxll-5.12.0-x64-py312/Drisk"
#abs_path = "C:/Users/86151/Desktop/dp/old_draft/mu_ast_neo4j/detail_analyze13.py"

file_table = {}
import_claim = {}
import_froms=[]
import_tree=[]
import_dir =[]
directories = {}
def get_file_content(abs_path):
    f = open(abs_path, 'r', encoding='utf-8-sig')  
    content = f.read()
    f.close()
    return content

def build_import_tree():
    for key,imports in import_claim.items():
        for import_item in imports:
            print("=============================================================")
            import_item.show()
            rp=import_item.import_path.replace('.','\\')+".py"
            rpd = import_item.import_path.replace('.','\\') if import_item.import_path!="" else "."
            if rp in file_table:
                if import_item.name == None:
                    import_tree.append((key,file_table[rp]))
                    print( key , "import ", file_table[rp])
                else:
                    import_froms.append((key,file_table[rp], import_item.name))
                    print(key , "import ", import_item.name," from ", file_table[rp])
                #TODO: import * not deal
            if rpd in directories:
                if rpd == ".":
                    fp=import_item.name+".py"
                else:
                    fp=rpd+"\\"+import_item.name+".py"
                import_dir.append((key, directories[rpd].id, fp))
                print(key , "import d", fp,"from", directories[rpd].id)

def deal_file(root, file, st: CodeEntityStorage, np:Neo4jPoster, file_id, sp):
    print("-"*40)
    print(f"找到Python文件: {file}", root)
    abs_path = root+'/'+file
    content = get_file_content(abs_path)
    tb = Treebuilder(root+'/', file, file_id, sp)
    tb.build_tree(content)
    st.store_file(tb.get_points(), tb.get_need(), abs_path)
    np.push_up_nodes(tb.type31, 31, file_id)
    np.push_up_nodes(tb.type32, 32, file_id)
    np.push_up_nodes(tb.type4, 4, file_id)
    np.push_up_nodes(tb.type5, 5, file_id)
    np.push_decorator_list(tb.decorator_list, file_id)
    import_claim[file_id] = tb.imports
    #sql_manager.batch_insert(tb.get_points(), tb.get_need(), abs_path, fnum)
    #np.parse(tb.get_points())

if __name__ == '__main__':
    time1= time.time()
    np = Neo4jPoster(uri, user, password)
    np.clear_all()
    st=CodeEntityStorage("c:/Users/86151/Desktop/dp/old_draft/analyzed_data", "C:/neo4j-community-5.15.0/import")
    #sql_manager = DatabaseManager("c:/Users/86151/Desktop/dp/old_draft/analyzed_data/code_analysis.db")
    ##
    file_num = 0
    for root, dirs, files in os.walk(aim_path):
        rel_dir=os.path.relpath(root, aim_path) if os.path.relpath(root, aim_path) else '.'
        p_dir=os.path.dirname(rel_dir) if os.path.dirname(rel_dir)!="" else '.'
        print("路径：",root,"|", rel_dir, "|", p_dir)
        sp=directories[p_dir] if p_dir in directories else None
        new_dir=CodeEntity(rel_dir,"Package",0,0,0,0,rel_dir,sp,id=len(directories))
        directories[rel_dir]=new_dir
        for file in files:
            if file.endswith('.py'):
                # 获取文件的完整路径
                full_path = os.path.join(root, file)
                # 获取相对于 aim_path 的路径
                rel_path = os.path.relpath(full_path, aim_path)
                file_table[rel_path]=file_num
                deal_file(aim_path, rel_path, st, np, file_num,new_dir)
                file_num+=1
                '''
    deal_file(abs_dir, abs_file, st)
    '''
    #sql_manager.link_all()
    st.link_all_definations()
    build_import_tree()
    np.final_deal(st.get_file_count(), import_froms, import_tree, import_dir, directories)
    time2=time.time()
    print("time:",time2-time1)