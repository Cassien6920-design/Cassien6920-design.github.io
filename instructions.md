# Cassien's Notebook — 网站维护与笔记发布手册

## 1. 基础信息

| 项目 | 配置 |
|---|---|
| 网站名称 | Cassien's Notebook |
| 网站框架 | Jekyll |
| 网站主题 | Chirpy |
| 部署方式 | GitHub Pages + GitHub Actions |
| 本地编辑器 | VS Code |
| 笔记来源 | Notion |
| 自动转换工具 | Python |
| Ruby 环境 | Ruby 3.3 |

**相关地址**

- 正式网站：https://cassien6920-design.github.io/
- GitHub 仓库：https://github.com/Cassien6920-design/Cassien6920-design.github.io
- 本地预览：http://localhost:4000
- 部署记录：https://github.com/Cassien6920-design/Cassien6920-design.github.io/actions

---

## 2. 网站目录结构

```text
Cassien6920-design.github.io/
├── _posts/                  # 所有文章与课程索引
│   ├── 2026-12-16-na-index.md
│   └── 2026-12-16-na-chapter-02.md
├── _tabs/                   # 网站导航页面
├── _data/                   # 网站相关数据
├── assets/
│   ├── css/
│   │   └── jekyll-theme-chirpy.scss
│   └── img/
│       └── notes/           # 课程笔记图片
├── scripts/
│   └── notion_to_chirpy.py  # 笔记自动转换脚本
├── _config.yml              # 网站全局配置
├── .github/                 # GitHub Actions 配置
├── Gemfile                  # Ruby 依赖配置
└── README.md
```

## 3. 启动网站

### 3.1 打开网站项目

在 Mac 终端执行：

```bash
cd ~/Documents/Cassien6920-design.github.io
code .
```

### 3.2 启动本地实时预览

在 VS Code 终端执行：

```bash
bundle exec jekyll serve --livereload
```

浏览器打开：

```text
http://localhost:4000
```

修改 Markdown 或 SCSS 文件后，按 `Command + S` 保存，Jekyll 将自动重新构建网站。

预览期间保持终端运行。如需执行其他命令，可新建一个终端。

停止预览：

```text
Control + C
```

修改 `_config.yml` 后，通常需要重新启动预览服务器。

---

## 4. 发布新笔记

### 4.1 在 Notion 中编写笔记

课程笔记标题统一采用以下格式：

```text
NA: Chapter 2 — Solutions of Equations in One Variable

ADS: Lecture 14 — Parallel Algorithms

CS106L: Lecture 1 — Streams
```

转换脚本根据课程缩写以及 Chapter、Lecture 编号自动识别课程和文件名。

### 4.2 从 Notion 导出

打开对应笔记页面，点击右上角 `··· → Export`。

设置如下：

| 选项 | 设置 |
|---|---|
| Export format | Markdown & CSV |
| Include content | Everything |
| Include subpages | 关闭 |

将导出的 ZIP 文件保存到本地，无须解压。

### 4.3 预览转换结果（可选）

在网站根目录执行：

```bash
python3 scripts/notion_to_chirpy.py "ZIP文件路径" --dry-run
```

例如：

```bash
python3 scripts/notion_to_chirpy.py \
"$HOME/Downloads/NA- Chapter 2 — Solutions of Equations in One Variable.zip" \
--dry-run
```

也可以先输入脚本命令，再从 Finder 将 ZIP 文件拖入终端，自动填入文件路径。

`--dry-run` 只显示转换结果，不修改任何文件。

### 4.4 正式转换笔记

```bash
python3 scripts/notion_to_chirpy.py "ZIP文件路径"
```

脚本会自动完成：

- 提取 Markdown 正文。
- 生成 Chirpy Front Matter。
- 转换数学公式格式。
- 提取图片并修改图片路径。
- 识别课程及章节编号。
- 生成或更新对应课程的索引文章。

以 NA Chapter 2 为例，将生成或更新：

```text
_posts/2026-12-16-na-chapter-02.md

_posts/2026-12-16-na-index.md

assets/img/notes/na/chapter02/
```

### 4.5 检查本地预览

在本地网站中检查：

- [ ] 文章标题及章节结构
- [ ] 行内数学公式
- [ ] 独立数学公式
- [ ] 图片加载
- [ ] 代码块和表格
- [ ] 课程分类
- [ ] 课程索引及文章链接

确认无误后再上传 GitHub。

### 4.6 提交并发布

首先检查文件状态：

```bash
git status
```

将笔记、课程索引和图片加入暂存区：

```bash
git add -A -- _posts/ assets/img/notes/
```

检查本次将要提交的修改：

```bash
git diff --cached --stat
git diff --cached
```

提交修改：

```bash
git commit -m "Add course notes"
```

推送至 GitHub：

```bash
git push origin main
```

提交说明应尽量具体，例如：

```bash
git commit -m "Add ADS Lecture 14 notes"
```

### 4.7 检查线上部署

打开 GitHub Actions 页面，检查最新一次 Build and Deploy 的状态。

| 状态 | 含义 |
|---|---|
| 绿色 | 部署成功 |
| 黄色 | 正在构建或部署 |
| 红色 | 部署失败，需要检查日志 |

部署完成后，访问正式网站。

若网站仍显示旧内容，可以在 Safari 中按 `Command + Option + R` 重新加载页面，或者使用无痕窗口访问。

---

## 5. 更新已有笔记

在 Notion 中修改原笔记，重新导出 ZIP。

预览更新：

```bash
python3 scripts/notion_to_chirpy.py "ZIP文件路径" --replace --dry-run
```

正式更新：

```bash
python3 scripts/notion_to_chirpy.py "ZIP文件路径" --replace
```

`--replace` 允许覆盖已有笔记及相应图片文件。

脚本会根据文章标识识别已有笔记，并默认保留原来的发布日期和文章链接。

注意：该操作可能覆盖之前直接在本地 Markdown 中进行的修改。因此，原则上应当将 Notion 作为笔记正文的主要维护来源。

检查本地网页后执行：

```bash
git status
git add -A -- _posts/ assets/img/notes/
git diff --cached --stat
git commit -m "Update course notes"
git push origin main
```

---

## 6. 课程分类与索引管理

### 6.1 课程分类规则

保留 Chirpy 原生 Categories 功能，使用两级分类。

| 课程缩写 | 二级分类 |
|---|---|
| ADS | ADS |
| NA | Numerical Analysis |
| CS | Computer Systems |
| OOP | Object-Oriented Programming |
| CS106L | CS106L |

整体分类规划：

```text
Course Notes
├── ADS
├── Numerical Analysis
├── Computer Systems
├── Object-Oriented Programming
└── CS106L

Research
└── Multi-Robot Systems

Projects

Personal Essays
```

### 6.2 自动更新课程索引

通常导入笔记时，脚本会自动更新课程索引，无须额外操作。

如需单独更新数值分析课程索引：

```bash
python3 scripts/notion_to_chirpy.py --index-only NA
```

更新 ADS 课程索引：

```bash
python3 scripts/notion_to_chirpy.py --index-only ADS
```

仅预览索引修改：

```bash
python3 scripts/notion_to_chirpy.py --index-only NA --dry-run
```

课程索引会按 Chapter 或 Lecture 的数字编号排序，而不是按照文章发布日期排序。

### 6.3 索引文件管理

自动生成的索引中会包含以下标记：

```html
<!-- course-index:start -->

<!-- course-index:end -->
```

这两个标记之间的内容由脚本负责维护，不建议手动修改。

课程介绍、参考教材、学习目标等自定义内容，应写在标记范围之外。

目前不使用 `pin: true` 置顶课程索引，避免多个课程索引占据网站首页。

---

## 7. 转换脚本参数说明

查看完整帮助：

```bash
python3 scripts/notion_to_chirpy.py --help
```

| 参数 | 用途 |
|---|---|
| `--replace` | 允许覆盖已有笔记 |
| `--dry-run` | 预览操作，不写入文件 |
| `--index-only NA` | 单独更新课程索引 |
| `--no-index` | 导入笔记但不更新索引 |
| `--course NA` | 手动指定课程 |
| `--category` | 手动指定二级分类 |
| `--slug` | 手动指定文章链接标识 |
| `--date` | 指定发布日期 |
| `--tags` | 设置文章标签，以逗号分隔 |
| `--repo` | 指定网站仓库路径 |

例如，手动指定课程与标签：

```bash
python3 scripts/notion_to_chirpy.py "笔记.zip" \
--course NA \
--category "Numerical Analysis" \
--tags "numerical-analysis,root-finding"
```

如果网站仓库移动到了其他目录：

```bash
python3 scripts/notion_to_chirpy.py "笔记.zip" \
--repo "新的网站仓库路径"
```

---

## 8. 手动编写网站文章

如果不通过 Notion，也可以直接在 `_posts/` 中创建 Markdown 文件。

文件命名规范：

```text
YYYY-MM-DD-article-name.md
```

文章模板：

```yaml
---
title: "Article Title"
date: 2026-12-16 00:00:00 +0800
categories: [Course Notes, Numerical Analysis]
tags: [numerical-analysis]
math: true
toc: true
---
```

在 Front Matter 下方编写 Markdown 正文即可。

常用属性：

| 属性 | 用途 |
|---|---|
| title | 文章标题 |
| date | 发布日期 |
| categories | 文章分类 |
| tags | 文章标签 |
| math | 启用数学公式 |
| toc | 启用文章目录 |
| mermaid | 启用 Mermaid 图表 |
| pin | 在首页置顶文章 |

图片统一存放在：

```text
assets/img/notes/课程缩写/章节编号/
```

Markdown 引用示例：

```markdown
![Figure](/assets/img/notes/na/chapter02/image.png)
```

---

## 9. 修改网站外观

自定义样式文件：

```text
assets/css/jekyll-theme-chirpy.scss
```

可在该文件中调整字体、字号、行距、标题和代码块样式。

例如：

```scss
.content {
  font-size: 18px;
  line-height: 1.8;
}

pre, code {
  font-family: Menlo, monospace;
  font-size: 15px;
}
```

上述为示例参数，可根据实际阅读效果调整。

注意保留 SCSS 文件原有的主题导入代码，不要直接覆盖整个文件。

修改完成后先在本地预览，再执行：

```bash
git add assets/css/jekyll-theme-chirpy.scss
git commit -m "Update website typography"
git push origin main
```

目前保留 Chirpy 原生布局和导航结构。

---

## 10. Git 常用命令

| 命令 | 用途 |
|---|---|
| `git status` | 查看文件修改状态 |
| `git diff` | 查看未暂存的修改 |
| `git diff --cached` | 查看已暂存的修改 |
| `git add 文件名` | 暂存指定文件 |
| `git add .` | 暂存当前目录下的所有修改 |
| `git commit -m "说明"` | 提交本地版本 |
| `git push origin main` | 上传本地提交 |
| `git pull --ff-only` | 同步远程更新 |
| `git log --oneline -5` | 查看最近五次提交 |
| `git restore 文件名` | 丢弃指定文件未暂存的修改 |
| `git restore --staged 文件名` | 取消暂存，保留文件修改 |

开始新一轮编辑前，如果本地工作区干净，可以先执行：

```bash
git pull --ff-only
```

注意：`git restore 文件名` 会丢弃对应的未暂存修改，应谨慎使用。

---

## 11. 常见问题

### 11.1 网页没有及时更新

检查 GitHub Actions 是否部署成功，再尝试强制刷新或无痕窗口。

### 11.2 本地预览无法启动

检查 Ruby 和 Bundler：

```bash
ruby -v
which ruby
bundle -v
```

重新安装依赖：

```bash
bundle install
```

启动预览：

```bash
bundle exec jekyll serve --livereload
```

### 11.3 Ruby 版本不兼容

当前项目使用 Ruby 3.3 环境。如需重新安装：

```bash
brew install ruby@3.3
```

若尚未配置对应 PATH：

```bash
echo 'export PATH="$(brew --prefix ruby@3.3)/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

不要重复添加已有的 PATH 配置，也不要卸载 macOS 自带的 Ruby。

### 11.4 转换脚本提示文件已经存在

先检查预览结果：

```bash
python3 scripts/notion_to_chirpy.py "笔记.zip" \
--replace --dry-run
```

确认需要覆盖后，使用 `--replace`。

### 11.5 数学公式或图片显示异常

检查：

- Front Matter 中是否包含 `math: true`。
- 数学公式的分隔符及转义是否正确。
- 图片路径是否与实际文件位置一致。
- 图片是否已经提交到 GitHub。

### 11.6 脚本升级后如何提交

```bash
git add scripts/notion_to_chirpy.py
git commit -m "Update Notion conversion script"
git push origin main
```

### 11.7 删除测试文章

如果不再需要 Hello World 测试文章：

```bash
git rm _posts/2026-12-16-hello-world.md
git commit -m "Remove test post"
git push origin main
```

---

## 12. 日常发布速查

### 打开项目

```bash
cd ~/Documents/Cassien6920-design.github.io
code .
```

### 启动预览

```bash
bundle exec jekyll serve --livereload
```

### 导入新笔记

```bash
python3 scripts/notion_to_chirpy.py "ZIP文件路径"
```

### 更新已有笔记

```bash
python3 scripts/notion_to_chirpy.py "ZIP文件路径" --replace
```

### 更新课程索引

```bash
python3 scripts/notion_to_chirpy.py --index-only NA
```

### 正式发布笔记

```bash
git status
git add -A -- _posts/ assets/img/notes/
git diff --cached --stat
git commit -m "Update course notes"
git push origin main
```

---

## 13. 维护原则

- Notion 负责笔记编写和内容维护。
- Python 脚本负责格式转换、图片处理和课程索引。
- VS Code 负责本地文件管理及网站样式修改。
- Jekyll 负责本地实时预览。
- Git 负责版本管理。
- GitHub Actions 负责自动构建和部署。
- GitHub Pages 负责公开展示。

所有内容均应先进行本地检查，再正式发布。

公开发布之前，注意检查个人隐私、课程资料版权及其他不适合公开的信息。