# gitscrub

[English](README.md) · **简体中文**

[![ci](https://github.com/xuange-hu/gitscrub/actions/workflows/ci.yml/badge.svg)](https://github.com/xuange-hu/gitscrub/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)


> **凭据泄露 / Git 取证** · 零依赖 · 证据式输出 · 两种格式同一结论

## 定位（一句话）
验证凭据是否真从 Git 历史抹除——解析 git log --all -p，只扫新增行，避免把「删掉的那行」误判为现存。

## 市场痛点
删掉 HEAD 里的密钥不等于抹掉历史；filter-repo 之后没人验证真的干净了。

## 安装

```bash
git clone https://github.com/xuange-hu/gitscrub
cd gitscrub
pip install -e .
gitscrub --help
```

装完就有 `gitscrub` 命令；也可以不装，直接 `python -m gitscrub`。

## 三步跑通

```bash
cd gitscrub
python -m gitscrub demo --dir demo-out --format json
```

真实输出（demo 用的提交是真值，不是占位符）：

```text
gitscrub report
  commits seen : 2
  verdict      : HISTORY_DIRTY
  findings     : 2
  [critical] GS003 GitHub personal token @ a1b2c3d4e5f6 config.py:1
             evidence: API_TOKEN = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd"
  [medium  ] GS005 generic credential @ a1b2c3d4e5f6 config.py:1
             evidence: API_TOKEN = "ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcd"
  note: a secret in history remains recoverable even if HEAD is clean; rotate the credential
```

第二个提交把 <code>API_TOKEN</code> 改成 <code>None</code>——HEAD 干净，历史仍然脏，这就是 <code>HISTORY_DIRTY</code> 唯一想说的那句话。

demo 只负责把报告打出来，不会让脚本变红（退出码 0）；要当门禁请用 `history --fail-on high`。

不传 `--format` 默认 text；传 `--format json` 得到结构化结果，两种格式**共用同一 Report**，结论一致。
`--fail-on critical|high|medium|low|none` 决定退出码：`history` 默认 `high`（漏一个 `ghp_` 就该红）；`demo` 固定 `none`，演示不该让脚本变红。

## 配置文件
`config/example.yaml` 给出关键可调参数（本工具本体零依赖，配置示例用于说明可调维度与集成方式）。

## 验证标准

```bash
PYTHONPATH=src python -m pytest -q -o addopts=
```

- 全部测试通过（本仓 7 项）
- text 与 json 的 finding 数与规则号一致
- demo 在干净目录可复现，输出含真实证据行
- 空输入必须产出可见 note（「无发现 ≠ 安全」）

## 设计身份

1. **证据可复核**：每条结论带行号 + 原始证据行，能自己验证而非被信任。
2. **静默即失败**：无命中时显式说明检测边界，不让用户误以为通过即安全。
3. **异常兜底宽**：解析失败给明确错误，不吞掉、不裸栈。

## 可扩展方向
直连 git plumbing 流式扫描；支持 bare repo；凭据自动轮换工单联动

## 许可
MIT · xuange-hu

## 同一支工具箱

单点工具各自好用，合起来才是流程：[seclint](https://github.com/xuange-hu/seclint)
按文件名把配置分派给十个审计器（Dockerfile / compose / .env / TLS / sshd /
sudoers / crontab / GitHub Actions / 密钥 / 镜像层），把各自的 SARIF 归并成一份报告，
并标出「两个不共享代码的引擎在同一行上都反对」的那几行。

其余工具：`entropy-lens`（熵扫描）、`jwt-forensics`（JWT 拆解）、
`gitscrub`（历史里的密钥）、`constant-time-audit`（时序侧信道候选点）、
`blast-radius`（凭据可达性）、`attest-chain`（声明与产物一致）、
`policy-ce-engine`（工具调用序列策略）、`prompt-inject-lint` / `mnemovet`
（注入诱导模式）、`sbom-poison-diff`（SBOM 投毒信号）、`pqscope`（后量子迁移）、
`ctwatch`（CT 新证书）、`bpfwarden`（eBPF 静态审计）、`workflowlint`（CI 配置）。

全库索引在 [@xuange-hu](https://github.com/xuange-hu)。
