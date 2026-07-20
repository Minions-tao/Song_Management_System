# Song Management System

本项目是一个歌曲数据管理系统，用于实现歌曲、歌手、歌单等音乐数据的管理。项目后端使用 Flask 和 MySQL，前端使用 Vue 2、Element UI 和 Axios，并通过 CDN 引入前端依赖。

## 功能简介

- 歌曲信息管理：支持查看、添加、修改和删除歌曲资料，维护歌曲名称、所属歌手、时长、发行年份等基础信息。
- 歌手信息管理：支持维护歌手档案，便于按歌手整理和关联其对应歌曲。
- 歌单信息管理：支持创建和管理歌单，并将不同歌曲加入到指定歌单中，方便按主题或使用场景进行分类。
- 多条件搜索查询：支持根据歌曲、歌手、歌单等信息进行组合查询，快速定位需要的音乐数据。
- 数据维护与校验：在录入和修改数据时对关键信息进行约束，减少重复、缺失或不一致的数据。

## 项目结构

```text
.
+-- app.py                  # Flask 后端入口和 API 路由
+-- schema.sql              # 数据库建表、约束、触发器和视图脚本
+-- stored_procedures.sql   # 存储过程脚本
+-- static/
|   +-- index.html          # 前端页面
|   +-- js/main.js          # Vue 前端逻辑
+-- data/
|   +-- test_data.sql       # 本地测试用的少量示例数据
+-- requirements.txt        # Python 依赖列表
```

## 忽略文件说明

仓库通过 `.gitignore` 排除了本地运行或开发过程中产生的非核心文件，例如：

- `__pycache__/` 等 Python 缓存文件
- `.env` 等本地数据库配置文件
- `venv/`、`.venv/` 等虚拟环境目录
- `.vscode/`、`.idea/` 等编辑器配置目录
- `*.log`、`*.tmp` 等日志和临时文件
- `node_modules/` 等可能产生的前端依赖目录
- `data/large_data.sql`，该文件属于可选的大批量测试数据，不是项目核心代码

如果需要大规模测试数据，可以在本地保留 `data/large_data.sql`，但默认不上传到 GitHub。

## 环境要求

- Python 3.10+
- MySQL 8.0+
- `requirements.txt` 中列出的 Python 依赖

前端依赖通过 `static/index.html` 中的 CDN 链接加载，不需要额外安装本地 Node.js 依赖。

## 运行方式

1. 安装 Python 依赖：

   ```bash
   pip install -r requirements.txt
   ```

2. 如需自定义数据库连接信息，可以在根目录创建 `.env` 文件：

   ```env
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your_password
   DB_DATABASE=music_system
   ```

3. 在 MySQL 中初始化数据库：

   ```sql
   SOURCE schema.sql;
   SOURCE stored_procedures.sql;
   SOURCE data/test_data.sql;
   ```

4. 启动 Flask 应用：

   ```bash
   python app.py
   ```

5. 在浏览器中访问：

   ```text
   http://localhost:8080
   ```

## 推荐仓库名称

推荐使用英文仓库名：

```text
song-management-system
```
