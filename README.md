# Embedded C AI Code Reviewer

基于 Claude AI 的嵌入式 C 代码自动审查工具，以 GitHub Action 形式集成到 PR 流程中。

## 功能特点

- **静态分析**：集成 `cppcheck`，自动检测 C 代码中的潜在 bug、内存泄漏、未初始化变量等问题
- **嵌入式专项审查**：针对嵌入式开发场景（中断服务程序、寄存器访问、`volatile` 修饰、动态内存分配等）提供定制化规则
- **AI 智能解读**：调用 Anthropic Claude API，将技术警告翻译为**人话版**的审查意见，附带具体修复建议
- **PR 内联评论**：直接在 Pull Request 的对应代码行发表评论，支持 CRITICAL / WARNING / SUGGESTION 三级 severity

## 快速开始

### 1. 在你的仓库中添加此 Action

将本仓库的 `.github/workflows/code-review.yml` 复制到你的嵌入式项目仓库的 `.github/workflows/` 目录下。

### 2. 配置 GitHub Secrets

在你的仓库 **Settings > Secrets and variables > Actions** 中添加：

| Secret 名称 | 说明 |
|-------------|------|
| `ANTHROPIC_API_KEY` | 你的 Anthropic API Key |
| `GITHUB_TOKEN` | 由 GitHub 自动生成，无需手动配置 |

### 3. 触发条件

当有 Pull Request 包含 `.c` 或 `.h` 文件变更时，Action 自动运行：

```
on:
  pull_request:
    paths:
      - '**/*.c'
      - '**/*.h'
```

## 项目结构

```
.
├── .github/workflows/code-review.yml   # GitHub Action 配置
├── reviewer/
│   ├── __init__.py
│   ├── static_analyzer.py              # cppcheck 封装 + 嵌入式规则
│   ├── ai_reviewer.py                  # Claude API 调用
│   ├── github_client.py                # GitHub PR 评论发布
│   └── main.py                         # 入口脚本
├── requirements.txt
└── README.md
```

## 审查示例

### 场景：中断服务程序中缺少 `volatile`

**原始代码：**
```c
uint32_t g_irq_flag = 0;

void TIM2_IRQHandler(void) {
    g_irq_flag = 1;
}
```

**AI 审查意见：**
> **WARNING: Missing volatile on shared variable**
>
> 变量 `g_irq_flag` 在中断服务程序中被修改，在主循环中被读取。编译器在 `-O2` 优化下可能将其缓存到寄存器，导致主循环永远读不到更新后的值。
>
> **建议修复：**
> ```c
> volatile uint32_t g_irq_flag = 0;
> ```

## 技术栈

- Python 3.11+
- [cppcheck](https://cppcheck.sourceforge.io/) - C/C++ 静态分析器
- [Anthropic Claude API](https://docs.anthropic.com/) - AI 代码审查
- GitHub Actions - CI/CD 自动化

## 作者

刘文浩 - 北京工业大学 电子信息工程（嵌入式方向）
