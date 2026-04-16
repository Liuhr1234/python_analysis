# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **Python code analysis and knowledge graph construction tool**. It walks a target Python codebase, extracts code entities (modules, classes, functions, calls, variables) using AST + LSP, enriches them with LLM-generated descriptions via Zhipu AI, and stores the result in both a Neo4j graph database and local binary/CSV files.

## Running the Analysis

**Main entry point:**
```bash
python ast_neo_main.py
```

Before running:
1. Set `aim_path` in `ast_neo_main.py:14` to the directory you want to analyze
2. Ensure Neo4j is running at `bolt://localhost:7687`
3. Update credentials in `ast_neo_main.py:8-10` and `neo4j_poster.py:7-9` if needed
4. Update the storage paths in `ast_neo_main.py:73` (base_dir and neo4j import dir)

**Test a single file with the parser only:**
```bash
python ast_analyze.py
```
(Set `root` and `file` variables in the `__main__` block at the bottom)

**Run LLM post-analysis on the Neo4j graph after loading:**
```bash
python neo4j_poster.py
```
(Invokes `module_analysis` on a specific file — edit the `__main__` block)

## Architecture

The pipeline runs in this sequence inside `ast_neo_main.py`:

```
1. os.walk(aim_path)
   └─► deal_file() per .py file
         ├─► Treebuilder (ast_analyze.py)
         │     ├─► ast.parse() → _analyze_node() recursively
         │     └─► MyMultilspyConfig (Multilspy_interact.py)
         │           └─► LSP go-to-definition for all call sites
         ├─► CodeEntityStorage.store_file() (loader.py)
         │     ├─► writes binary .bin files (root/, node/)
         │     ├─► calls Zhipu LLM for function descriptions
         │     └─► writes CSV files for Neo4j bulk import
         └─► Neo4jPoster.push_up_nodes() (neo4j_poster.py)
               └─► creates typed nodes in Neo4j

2. st.link_all_definations()   — cross-file call resolution
3. build_import_tree()         — resolve import statements
4. np.final_deal()             — bulk CSV load + create all relationships
```

### Key components

| File | Role |
|---|---|
| `ast_analyze.py` | `Treebuilder` class — walks AST, builds `CodeEntity` tree, classifies nodes into type31/32/4/5 buckets |
| `code_entity.py` | `CodeEntity` data model; `import_class` for import statements |
| `Multilspy_interact.py` | LSP client wrapper using the local `multilspy/` library |
| `loader.py` | `CodeEntityStorage` — binary storage (struct-packed) + CSV export for Neo4j |
| `neo4j_poster.py` | `Neo4jPoster` — creates/connects nodes; also runs top-down LLM enrichment via Cypher queries |
| `LLM.py` | `zhipuCaller` — wraps Zhipu AI `glm-4.7-flash` API |
| `sql.py` / `sql_loader.py` | Alternative SQLite storage (not used in current main flow) |

### Entity type classification in `Treebuilder`

- **`points`** (all roots) — Module, class, function, asyncfunction nodes
- **`type31`** — module-level globals / names
- **`type32`** — class-level globals / `__init__` assignments
- **`type4`** — structural blocks (for, while, if, with) at class/module scope
- **`type5`** — local variables and inner-scope nodes
- **`need_deal`** — call sites to be resolved via LSP

### Neo4j node labels and relationships

Nodes: `:root` (Module/class/function), `:type31`, `:type32`, `:type4`, `:type5`, `:decorator`, `:Directory`

Relationships: `BELONG_TO`, `import`, `import_from`, `dir_belong`, `var_call`, `decorator_call`

## Configuration (all hardcoded — no .env)

| Setting | Location |
|---|---|
| Neo4j URI/user/password | `ast_neo_main.py:8-10`, `neo4j_poster.py:7-9` |
| Target directory to analyze | `ast_neo_main.py:14` (`aim_path`) |
| Binary storage dir | `ast_neo_main.py:73` (first arg to `CodeEntityStorage`) |
| Neo4j import dir | `ast_neo_main.py:73` (second arg — must be Neo4j's `import/` folder) |
| Zhipu AI API key | `LLM.py:5` |

## Dependencies

No `requirements.txt`. Install manually:
```bash
pip install neo4j zai
```
The `multilspy/` directory is a local copy (not installed as a package).
