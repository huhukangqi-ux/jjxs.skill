# jj_agent

晋江文学城言情区 VIP 金榜抓取工具，作为 Claude Code skill 运行。

## 功能

- 抓取6大分区 VIP 金榜前5本：古代言情、现代言情、幻想现言、古代穿越、奇幻言情、未来游戏悬疑
- 深度进入详情页：书名、作者、类型、收藏数、完整简介
- Claude AI 自动生成约100字摘要（含故事背景、人物设定、核心冲突、网文看点）
- 结果保存为 JSON + CSV
- 支持周报模式：分析本周收藏增长趋势

## 安装

```bash
claude plugin install https://github.com/YOUR_USERNAME/jj_agent
```

## 配置

安装后设置以下环境变量：

```bash
# 晋江登录 Cookie（在浏览器登录晋江后，从开发者工具 → Network → 任意请求 → Cookie 复制）
export JJ_COOKIE="your_jjwxc_cookie_here"

# Anthropic API Key（用于生成摘要）
export ANTHROPIC_API_KEY="sk-ant-..."
```

建议写入 `~/.bashrc` 或 `~/.zshrc` 永久生效。

## 使用

在 Claude Code 中输入：

```
/jj
```

附加周报：

```
/jj 周报
```

## 依赖

```
requests
beautifulsoup4
anthropic
```

首次运行时 skill 会自动执行 `pip install`。
