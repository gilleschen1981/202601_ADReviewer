# Collect命令使用指南

## 概述

`collect`命令用于递归收集Confluence页面及其所有子页面的内容和评论。支持直接使用URL或页面ID作为参数。

## 基本语法

```bash
adreviewer collect <URL_OR_PAGE_ID> [OPTIONS]
```

## 参数说明

### 必需参数

- **URL_OR_PAGE_ID**: Confluence页面的URL或页面ID
  - 可以是完整的Confluence URL
  - 也可以是纯数字的页面ID

### 可选参数

- **--max-depth INTEGER**: 最大递归深度，默认值为10
  - 控制向下收集多少层子页面

- **--include-comments / --no-include-comments**: 是否包含页面评论
  - 默认为True（包含评论）
  - 设置为`--no-include-comments`可跳过评论收集

- **--output TEXT**: 输出目录或JSON文件路径
  - 默认为"data"
  - 仅在使用 `--save-collection` 时有效
  - 如果指定目录，会自动生成文件名
  - 如果指定`.json`文件，会使用该文件名

- **--save-collection / --no-save-collection**: 是否保存集合文件
  - 默认为False（不保存集合文件）
  - 设置为True时，会生成一个包含所有页面的JSON文件
  - 无论此选项如何，每个页面都会单独保存为 `page_{id}.json`

## 支持的URL格式

### 1. /display/路径格式（推荐 - 自动查询页面ID）
```bash
# 使用space key和页面标题，系统会自动查询页面ID
adreviewer collect "https://wiki.example.com/display/LIGAL/Decisions"
adreviewer collect "https://wiki.example.com/display/TEAM/Project+Documentation"
```
**说明**: 这种格式会先通过Confluence API查询获取实际的页面ID，然后再进行收集。

### 2. /spaces/路径格式
```bash
adreviewer collect "https://wiki.example.com/spaces/TEAM/pages/123456789/Page+Title"
```

### 3. /wiki/spaces/路径格式 (Atlassian Cloud)
```bash
adreviewer collect "https://example.atlassian.net/wiki/spaces/DEV/pages/987654321/My+Page"
```

### 4. viewpage.action格式
```bash
adreviewer collect "https://wiki.example.com/pages/viewpage.action?pageId=111222333"
```

### 5. /display/路径格式（带pageId参数）
```bash
adreviewer collect "https://wiki.example.com/display/SPACE/Page+Title?pageId=444555666"
```

### 6. 直接使用页面ID
```bash
adreviewer collect 123456789
```

### 7. 不带协议的URL（会自动补充https://）
```bash
adreviewer collect wiki.example.com/pages/123456789/Page+Title
adreviewer collect wiki.example.com/display/TEAM/Page+Title
```

## 使用示例

### 示例1: 基本使用 - 收集页面及所有子页面

```bash
adreviewer collect "https://wiki.example.com/pages/123456789/Architecture+Design"
adreviewer collect "https://wiki.dentsplysirona.com/display/LIGAL/Decisions"
```

这会：
- 从指定的根页面开始
- 递归收集所有子页面（最多10层）
- 包含每个页面的评论
- 保存到`data/pages/`目录

### 示例2: 限制收集深度

```bash
adreviewer collect "https://wiki.example.com/pages/123456789" --max-depth 3
```

只收集3层深度的子页面。

### 示例3: 不包含评论

```bash
adreviewer collect 123456789 --no-include-comments
```

只收集页面内容，跳过评论。

### 示例4: 保存集合文件

```bash
# 保存一个包含所有页面的集合JSON文件
adreviewer collect "https://wiki.example.com/pages/123456789" --save-collection

# 指定集合文件的路径
adreviewer collect "https://wiki.example.com/pages/123456789" --save-collection --output my_project_docs.json
```

使用 `--save-collection` 选项会生成一个包含所有页面的JSON文件，同时仍会保存每个页面的单独文件。

### 示例5: 完整示例 - 组合使用多个选项

```bash
# 深度为5，包含评论，并保存集合文件
adreviewer collect "https://wiki.example.com/pages/123456789/Project+Docs" \
  --max-depth 5 \
  --include-comments \
  --save-collection \
  --output data/project_docs.json
```

### 示例6: 使用Atlassian Cloud URL

```bash
adreviewer collect "https://yourcompany.atlassian.net/wiki/spaces/ENG/pages/123456789/Technical+Specs"
```

### 示例7: 使用viewpage.action格式的URL

```bash
adreviewer collect "https://wiki.example.com/pages/viewpage.action?pageId=123456789"
```

## 输出结果

命令执行成功后，会生成以下文件：

### 默认输出：单个页面文件
```
data/pages/page_<page_id>.json
```

**默认行为**：每个页面都会保存为单独的JSON文件，文件名格式为 `page_{页面ID}.json`

优点：
- 每个页面独立保存，便于单独处理
- 如果收集中断，已收集的页面不会丢失
- 支持增量收集和更新
- 文件小，易于管理和版本控制

### 可选：集合文件（使用 `--save-collection`）
```
data/pages/collection_<page_id>_<timestamp>.json
```

仅当使用 `--save-collection` 选项时才会生成此文件。

包含所有收集到的页面数据的完整JSON文件，适用于：
- 需要一次性处理所有页面的场景
- 作为完整快照备份
- 与其他工具集成时需要单一文件

## 输出数据结构

每个页面包含以下信息：

```json
{
  "id": "123456789",
  "title": "页面标题",
  "content": "页面内容（Markdown格式）",
  "space_key": "TEAM",
  "author": "作者姓名",
  "created": "2024-01-01T00:00:00",
  "updated": "2024-01-02T00:00:00",
  "version": 5,
  "url": "https://wiki.example.com/...",
  "parent_id": "987654321",
  "children_ids": ["111111111", "222222222"],
  "labels": ["tag1", "tag2"],
  "comments": [
    {
      "id": "comment_id",
      "author": "评论者",
      "created": "2024-01-02T10:00:00",
      "content": "评论内容"
    }
  ]
}
```

## 命令执行过程

运行collect命令时，你会看到以下输出：

### 默认模式（仅保存单个页面文件）

```
Collecting Confluence pages
Page URL/ID: https://wiki.example.com/pages/123456789
Page ID: 123456789
Max depth: 10
Include comments: True

⠋ Collecting pages...

✓ Collection complete!
✓ Collected 15 pages
✓ Collected 42 comments
✓ Individual pages saved to: /path/to/data/pages
```

### 使用 `--save-collection` 选项

```
Collecting Confluence pages
Page URL/ID: https://wiki.example.com/pages/123456789
Page ID: 123456789
Max depth: 10
Include comments: True

⠋ Collecting pages...

✓ Collection complete!
✓ Collected 15 pages
✓ Collected 42 comments
✓ Collection file saved to: /path/to/data/pages/collection_123456789_20240102_120000.json
✓ Individual pages saved to: /path/to/data/pages
```

## 错误处理

### URL解析错误

如果提供的URL格式不正确：

```bash
adreviewer collect "https://google.com/invalid"
```

会显示错误：

```
Error: Cannot extract page information from URL: https://google.com/invalid
Supported formats:
  - https://wiki.example.com/pages/123456789/Page+Title
  - https://wiki.example.com/display/SPACE/Page+Title
  - https://wiki.example.com/viewpage.action?pageId=123456789
  - Or just provide the page ID directly: 123456789
```

### 页面查询错误

如果使用 `/display/` 格式但无法找到对应页面：

```bash
adreviewer collect "https://wiki.example.com/display/INVALID/NonExistent"
```

会显示错误：

```
Space: INVALID
Title: NonExistent
Looking up page ID...
Error looking up page: Could not find page with space=INVALID and title=NonExistent
```

### 连接错误

如果无法连接到Confluence服务器，会显示相应的错误信息，并提示检查网络连接和认证配置。

## 后续操作

收集完成后，你可以：

### 1. 生成审核规则

```bash
adreviewer rule generate data/pages/collection_123456789_*.json
```

从收集的页面评论中提取审核规则。

### 2. 审核文档

```bash
adreviewer check pages data/pages/collection_123456789_*.json
```

使用生成的规则审核文档。

### 3. 查看单个页面

```bash
cat data/pages/page_123456789.json | jq
```

使用jq查看格式化的JSON数据。

## 提示和技巧

### 获取页面ID

从Confluence页面URL中获取页面ID的方法：

1. 查看浏览器地址栏的URL
2. 查找包含`/pages/` 后面的数字
3. 或者查找`pageId=`参数的值
4. 或者直接使用 `/display/` 格式URL，系统会自动查询页面ID

示例：
- `https://wiki.example.com/pages/123456789/Title` → 页面ID是 `123456789`
- `https://wiki.example.com/viewpage.action?pageId=123456789` → 页面ID是 `123456789`
- `https://wiki.example.com/display/TEAM/Title` → 自动查询页面ID

### 文件管理

**默认行为（推荐）**：
- 每个页面保存为 `data/pages/page_{id}.json`
- 文件独立，易于管理和版本控制
- 支持增量收集和单独更新

**何时使用 `--save-collection`**：
- 需要一次性导入所有页面到其他系统
- 需要完整的快照备份
- 与需要单一文件的工具集成

**查看收集的页面**：
```bash
# 列出所有收集的页面
ls data/pages/page_*.json

# 查看单个页面
cat data/pages/page_123456789.json | jq

# 统计收集了多少页面
ls data/pages/page_*.json | wc -l
```

### 增量收集

由于每个页面都会保存单独的文件，你可以：

1. 先运行一次collect命令
2. 如果中途失败，已收集的页面会保留在 `data/pages/` 目录
3. 检查已收集的页面：`ls data/pages/page_*.json`
4. 修复问题后重新运行（注意：当前版本会重新收集所有页面）

### 性能考虑

- 页面层级越深，收集时间越长
- 评论较多的页面会增加收集时间
- 建议先用较小的`--max-depth`测试
- 如果不需要评论，使用`--no-include-comments`可大幅提升速度

## 常见问题

### Q: 支持私有Confluence实例吗？

A: 是的，需要在`.env`文件中配置相应的认证信息。

### Q: 可以并发收集多个页面吗？

A: 当前版本是串行收集，未来可能会添加并发支持。

### Q: 收集的内容是什么格式？

A: 页面内容会转换为Markdown格式，原始HTML也会保存在单独字段中。

### Q: 如何处理大型页面树？

A: 使用`--max-depth`限制深度，或者分批收集不同的子树。
