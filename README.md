# python_analysis
节点（按优先级排序）
一类 包括package，module，class，function
包含名称，源码，类型，范围，文件路径，id1，特别的module id=0
二类 call包括各种对第一类的引用
包含名称，源码，类型，范围，文件路径，id2，pid1
三类 直接隶属module（1），class或隶属class __init__函数的定义（2）（只考量被定义者，如a=b只将a列入三类，而b归为四类。
（1）包含名称，源码，类型，范围，文件路径，id31
（2）包含名称，源码，类型，范围，文件路径，id32，pid1
四类 直接隶属module，class或隶属class __init__函数的各种操作（这里条件语句如if，for中的定义不作为第三类处理；另外此类代码无需寻找定义）
包含名称，源码，类型，范围，文件路径，id4，pid1
五类 隶属于function的各种操作及函数调用的参数
包含名称，源码，类型，范围，文件路径，id5，funcid1，pid1

关系
Import 文件调用（1，1）MM
Belong 从属关系（1，1）
Heritage 类继承（1，1）CC
!Decorator装饰器（1，1）（ decorator_list=[Name(id='property', ctx=Load())] ）？需要抛弃lsp方式
Belong call 从属引用（1，2）
Define 定义（2，1）
Global define belong 从属全局定义（1，31）
Class define belong 从属类内定义（1，32）
Direct belong 直接从属（1，4）
Function belong 函数内操作（1，5）
Var call global 局部操作对于全局变量的调用（5，31）
var call class 局部操作对于类内变量的调用（5，32）
# !:未实现


对python语法树的解析
Package，Module（文件夹，文件）的信息存在主程序内存，文件内ast节点解析的信息当场转存到文件或者数据库。
Ast节点分析
主干节点（一类）
Module节点：包含整个文件的内容，id设置为0，是文件内python语法树的根节点。分析时依次分析其body内的内容。从属节点包括一类的class，function和3类的所有节点。可以被import调用。
Class节点：包含整个python类的内容。分析时分析基类base和body。从属节点包括一类的function，即3类的所有节点。可以被call调用。
Function节点：包含整个python函数的内容。id自增。分析时遍历args中的参数（加入need列表），再依次分析body内的语句。特殊情况：若函数名为__init__且父节点为class，则type标记为function_init。从属节点包括3类的所有节点。可以被call调用，并将节点加入父节点的子列表。
  AsyncFunction节点：包含异步函数的内容，结构与Function节点相同。分析时遍历args参数，再依次分析body语句。从属节点包括3类的所有节点。

  定义处理

  Assign节点：不创建Assign本身的实体节点。分析时根据赋值目标类型和父节点类型分三条路径：
  - targets[0]为ast.Name，父为Module且connect_type="direct_belong_module" → 创建global_Module节点，存入type31；
  - targets[0]为ast.Name，父为class或function_init且connect_type="belong" → 创建global_Class节点，存入type32；
  - targets[0]为ast.Name，其他情况 → 创建local节点，设置def_id，存入type5；
  - targets[0]为ast.Attribute → 以connect_type="assign_target"递归分析attribute。

  最后以connect_type="assign_value"分析value。

  AnnAssign节点：逻辑同assign

  Global节点：对声明的每个名称创建global类型实体节点，id=len(type31)，存入type31（全局变量根节点列表）。
  Nonlocal节点：创建nonlocal实体节点，按二级父类的类型存入type31, type32, type5
  Starred节点：创建star实体节点，按二级父类的类型存入type31, type32, type5
。


  循环与条件判定

  以下节点共享相同的存储逻辑：若父节点为class或Module，存入type4（id=len(type4)）；否则存入type5（id=len(type5)，并设置def_id）。

  For节点：分析时创建For实体节点，再以connect_type="for_body"遍历body中的语句，以connect_type="for_condition"分析迭代对象iter。

  AsyncFor节点：与For节点结构相同，type标记为asyncFor，同样分析body和iter。

  While节点：分析时创建while实体节点，以connect_type="while"分析条件test。不分析body内的语句（body中的节点由父节点代为管理）。

  If节点：分析时创建if实体节点（忽略test条件），遍历body和orelse中的语句，均透传到父节点（非挂在if节点下）。

  With节点：分析时创建with实体节点，遍历items，对每个item的context_expr递归分析。

  Try节点：不创建实体节点。分析时透传父节点，遍历body中每个子节点继续分析（handler等被忽略）。

  AsyncWith节点：与With节点类似，type标记为asyncwith。分析时同时遍历body和items的context_expr（注意：body中元素被直接分析，非context_expr，与With不同）。

    
  Import节点
  Import节点：不创建CodeEntity。对每个alias创建import_class对象（记录路径、模块名、行列号、asname），存入self.imports列表。import的路径都是是相对代码运行地址的相对路径，无需过多处理。
  ImportFrom节点：不创建CodeEntity。对每个alias创建import_class对象（同时记录被导入的名称alias.name和来源模块node.module ），存入self.imports列表。importfrom的路径可以是相对代码的./..形式或者是相对运行地址的绝对导入形式。
Python Import 逻辑总结
  1. 导入的基本类型
  绝对导入（Absolute Import）
  import module_name
  from package.module import function
  - 从 sys.path 搜索路径开始查找
  - 完整指定模块路径
  相对导入（Relative Import）
  from . import module          # 当前目录
  from .subpackage import module  # 当前目录的子包
  - 只能在包内使用，不能在顶层脚本使用
  - 基于当前模块的位置
  2. 导入搜索路径（sys.path）
  Python 按以下顺序搜索模块：
  import sys
  print(sys.path)
  搜索顺序：
  1. 当前脚本所在目录（或当前工作目录）
  2. PYTHONPATH 环境变量指定的目录
  3. 标准库目录
  4. site-packages 目录（第三方库）

● 3. 导入执行过程

  import mymodule
  执行步骤：
  1. 检查 sys.modules 缓存（已导入的模块）
  2. 如果未缓存，在 sys.path 中搜索模块
  3. 找到后，执行模块代码（只执行一次）
  4. 创建模块对象，加入 sys.modules
  5. 在当前命名空间创建引用

  4. 不同导入语法的区别

  # 方式1：导入模块
  import math
  # 方式2：导入特定内容
  from math import sqrt
  # 方式3：导入所有（不推荐）
  from math import *  # 可能造成命名冲突
  # 方式4：别名
  import numpy as np

  5. 实际项目结构示例

  myproject/
  ├── main.py              # 入口文件
  ├── config.py
  └── utils/
      ├── __init__.py
      ├── helper.py
      └── database.py

  在 main.py 中：
  import config                    # 同级目录
  from utils import helper         # 子包
  from utils.database import DB    # 子包的模块

  在 utils/helper.py 中：
  from . import database           # 相对导入：同目录
  from .. import config            # 相对导入：上级目录
  import utils.database            # 绝对导入
  6. 关键区别总结

  ┌───────────────────┬──────────┬──────────────────┬───────────────────────┐
  │     导入方式      │ 搜索起点 │     使用场景     │         示例          │
  ├───────────────────┼──────────┼──────────────────┼───────────────────────┤
  │ import a          │ sys.path │ 标准库、第三方库 │ import os             │
  ├───────────────────┼──────────┼──────────────────┼───────────────────────┤
  │ from . import a   │ 当前包   │ 包内模块互引     │ from . import utils   │
  ├───────────────────┼──────────┼──────────────────┼───────────────────────┤
  │ from .. import a  │ 上级包   │ 跨子包引用       │ from .. import config │
  ├───────────────────┼──────────┼──────────────────┼───────────────────────┤
  │ from pkg import a │ sys.path │ 导入包的子模块   │ from os import path   │
  └───────────────────┴──────────┴──────────────────┴───────────────────────┘




  ---
  实体节点（三类）
  Expr节点：不创建实体节点，直接透传parent和connect_type分析其value（包装节点，起穿透作用）。
  Name节点：创建name实体节点，connect_type被设置为len(type5)（实为数值型id）。根据父节点类型决定存储位置：父为Module存入type31，父为class或function_init存入type32，其他存入type5。所有路径均设置def_id。

  调用节点

  Attribute节点：分析时根据node.value类型分支：
  - value为ast.Name("self") → 创建attribute_self节点（col_offset偏移+1，取self后的属性名）；
  - value为其他ast.Name → 创建attribute节点（以value.id为name）；
  - value为其他类型 → 递归分析value后直接返回，不创建节点。

  存储路径：父为Module时，assign_target→type31，否则→type4；父为class或function_init时，assign_target→type32，否则→type4
  ；其他情况下connect_type为need或assign_target时→type5，并设置def_id。

  两种情况均将节点存入need_deal（待后续处理列表，而非self.points）。最后遍历args以connect_type="arg"递归分析。

  Call节点：根据node.func类型：
  - ast.Name → 使用func.id为name，检查排除列表后创建call节点；
  - ast.Attribute → 使用func.attr为name，创建call节点（行列号取attr部分）。

  # **kwargs → 不是 Starred，是 Call 节点的 keywords 字段
  func(**kwargs)
  # → Call(keywords=[keyword(arg=None, value=Name('kwargs'))])

￥运算操作节点

  以下节点均用相同的处理逻辑，不创建实体节点，直接透传parent分析子树。

  FormattedValue节点：不创建实体节点，透传parent和connect_type分析value。

  Interpolation节点：不创建interpolation实体节点，分析value。

  JoinedStr节点：不创建实体节点，遍历每个value透传parent和connect_type递归分析（f-string的穿透处理）。

  Compare节点：不创建实体节点。分析left，再对每个comparator以运算符op作为connect_type递归分析。

  BinOp节点：不创建binop实体节点，name为运算符符号（通过_get_operator_symbol获取）。分析left和right。

  UnaryOp节点：不创建unaryop实体节点。分析operand。

  BoolOp节点：不创建boolop实体节点。遍历分析每个value。

  Return节点：不创建实体节点。分析时若存在返回值，以connect_type="return"递归分析其value。

  AugAssign节点：分析target、value。


  Subscript节点：不创建实体节点。遍历分析每个value。

  List节点：不创建实体节点，遍历分析elts。

  Tuple节点：不创建实体节点，遍历每个元素递归分析（透传parent和connect_type）。


  次要节点（可忽略）
  Match节点：创建match实体节点，存入self.points，不递归分析子节点。
  Raise节点：直接返回，不做任何处理。
  TryStar节点：直接返回，不做任何处理。（已经在当前版本不适用）
  Assert节点：直接返回，不做任何处理。
  Del节点：直接返回，不做任何处理（功能已注释禁用）。
  Constant节点：不分析节点。


对于LLM分析的思路

一，人工指定一个文件M1（module）作为原点；
二，分析Module类，按物理顺序分析该文件基本信息，分析与M1有Global define belong连接的31类节点g、Direct belong 链接的4类节点d和Belong call的2类节点c。
对于g类节点，将g的源码与M1的文件信息一同传给LLM，得到结果，更新M1的文件信息并添加g节点的描述信息。
对于d类节点，将d的源码与M1的文件信息一同传给LLM，得到结果，更新M1的文件信息。
对于c类节点，先寻找c对应的调用节点func，若func未分析，则分析func（三），若func的分析信息已经具备，将分析信息、c的源码与M1的文件信息一同传给LLM，得到结果，更新M1的文件信息，添加call节点的描述信息。
三，分析一类
1．分析class类C，先分析该类从属的文件FILE，然后按物理顺序分析该类基本信息，分析与C有Global define belong连接的32类节点g、Direct belong 链接的4类节点d和Belong call的2类节点c。
对于g类节点，将g的源码、C从属的文件的信息与C的类信息一同传给LLM，得到结果，更新C的类信息并添加g节点的描述信息。
对于d类节点，将d的源码与C的文件信息与C的类信息一同传给LLM，得到结果，更新C的类信息。
对于c类节点，先寻找c对应的调用节点func，若func未分析，则分析func（三），若func的分析信息已经具备，将c的源码与M1的文件信息一同传给LLM，得到结果，更新M1的文件信息，添加call节点的描述信息。
？将类源码传给大模型最终更新C的类信息
2．分析function类F，先分析该类从属的文件FILE和类（如果有的话），按物理顺序分析该文件基本信息，分析与C有Global define belong连接的32类节点g、Direct belong 链接的5类节点d和Belong call的2类节点c。
详细方式和class相同，但是要附加
？将函数源码传给LLM最终跟新function的信息
#？可以考虑取消或更改
