# 协作开发规则（共建说明）

> 本仓库为小组课程大作业，多人协作。请每位成员按以下规则提交代码，避免冲突。

## 一、开始之前

1. 安装 Git，注册 GitHub 账号
2. 接受仓库协作者邀请（组长发送，邮件或通知里点 Accept）
3. 克隆仓库到本地（只需一次）：

```bash
git clone https://github.com/Rowanne112/online-shopping-dbms.git
cd online-shopping-dbms
```

## 二、每次提交的流程

**1. 建自己的分支**（`xxxx` 换成你的名字拼音，如 `lumingzhi`）：

```bash
git checkout -b xxxx
```

**2. 只改自己模块的文件**，然后把改动加入暂存区：

```bash
git add .
git commit -m "简短说明：你做了什么"
```

**3. 推送你的分支到远程**：

```bash
git push origin xxxx
```

**4. 发 Pull Request**：去仓库网页，点 **Compare & pull request**，标题写清模块名，发给组长合并。

## 三、三条硬规矩

| 规矩 | 原因 |
|---|---|
| **不要直接推 `main`**，一人一个分支 | 避免互相覆盖 |
| **只改自己模块的文件**，公共文件（`README.md`、`CONTRIBUTING.md`、建库脚本）由组长统一改 | 作业本身是每人一块、不重叠 |
| **不确定放哪个目录，先在群里问** | 比提交后返工省时间 |

## 四、提交信息写法

- 好的写法：`add Product CRUD functions`、`fix cart quantity bug`
- 不好的写法：`update`、`123`、`改了改`

## 五、分工对照（本仓库 / 在线购物平台）

| 成员 | 负责模块 | 主要文件 |
|---|---|---|
| C | 建库脚本 + 用户管理 | `sql/`、`web/includes/db_config.php` |
| B | LDM + PDM 建模 | 建模源文件（提交前问组长目录） |
| E | 9 类 SQL 查询 | `sql/` 下的查询脚本 |
| D（组长） | Product CRUD + 演示 | `web/includes/db_functions.php` |
| A | 需求 + 报告统稿 | 文档（提交前问组长目录） |

> 起步顺序：C 先交改造版 SQL（扩到 10 实体）→ B 定稿建模 → E 写 9 类 SQL → 组长做 Product CRUD → A 统稿 → 组长打包提交。
