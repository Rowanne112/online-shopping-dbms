# Online Shopping Platform · DBMS Course Project

> 深圳大学《数据库系统》课程大作业 · **在线购物平台**（全英文交付）
> 组长：D · CRUD 实体：**Product** · 队名待定

## 这是什么仓库

本仓库存放 **在线购物平台** 项目的数据库建模脚本与 Web 应用层代码。

当前 `sql/` 与 `web/` 下的代码是**可复用骨架**，来自本人此前完成的一个课程实验（校园二手物品转让平台）。该实验场景与本大作业相近，其库结构、PHP 数据访问层与页面骨架可直接改造起步。**这是起点，不是最终成品**——大作业要求在实体数量、关系标注、SQL 种类、交付语言上都有更高标准，详见 [`docs/reuse-guide.md`](docs/reuse-guide.md)。

## 技术栈

| 层 | 技术 |
|---|---|
| 数据库 | MySQL（建库脚本 / 视图 / 索引 / 触发器 / 存储过程） |
| Web 后端 | PHP + mysqli（预处理语句，防 SQL 注入） |
| 前端 | HTML5 + CSS3 |

## 目录结构

```
.
├── sql/
│   └── campus_trade.sql          # 历史实验建库脚本：8 实体 7 联系，含视图/索引/触发器/存储过程/测试数据
├── web/
│   ├── index.php                 # 登录 / 注册入口
│   ├── home.php                  # 前台：商品浏览、搜索、购物车、收藏、下单
│   ├── admin.php                 # 后台：商品管理、投诉处理
│   ├── logout.php                # 退出登录
│   ├── style.css                 # 页面样式
│   └── includes/
│       ├── db_config.php         # 数据库连接配置（本地开发默认值）
│       ├── auth_check.php        # 登录鉴权
│       └── db_functions.php      # 15 个增删改查函数（可整体改造复用）
├── CONTRIBUTING.md               # 小组协作规则：分支命名、PR 流程、提交规范
└── docs/
    └── reuse-guide.md            # 复用改造清单：哪些能直接改、哪些必须重写
```

## 参与协作

本仓库为小组共同开发，提交代码前请先阅读 [`CONTRIBUTING.md`](CONTRIBUTING.md)：一人一分支、不直接推 `main`、只改自己模块，通过 Pull Request 合并。

## 本地运行

```bash
# 1. 导入建库脚本
mysql -u root -p < sql/campus_trade.sql

# 2. 修改 web/includes/db_config.php 中的连接参数
#    $conn = new mysqli('localhost', 'root', '', 'campus_trade');

# 3. 将 web/ 目录置于 PHP + MySQL 环境（如 XAMPP / phpStudy）下访问
#    默认账号：admin / admin123（管理员）、user1 / u1pass123（普通用户）
```

> 注意：脚本中的邮箱（`@example.edu`）、手机号（`1380000000x`）均为虚构测试数据，不含真实个人信息。

## 复用边界（重要）

本仓库的代码是历史实验场景，**必须按大作业要求改造**，不能整份照搬：

1. **8 实体 → ≥10 实体**：至少补 2 个（建议 `address`、`order_item`、`payment`）。
2. **订单一单多品**：历史 `order.item_id` 为 UNIQUE（一单一品），电商需拆出 `order_item` 形成 N:N。
3. **四种关系标注**：1:1 / 1:N / N:1 / N:N 需在 LDM 中重画标明。
4. **全英文交付**：表名注释、界面、按钮、报错、报告、PPT 全部英文。
5. **9 类 SQL 自行编写**：除法查询、相关子查询、集合运算等无现成答案，需独立实现。

## 我的角色

- 组长：统筹分工、收齐材料打包提交
- 技术负责：Product 模块的 CRUD 实现（`db_functions.php` 中 `addItem` / `updateItem` / `deleteItem` / `browseItems` 可直接改造）、演示 PPT
