# MCP -32700 Parse Error：30 秒排查卡

适用于本地 stdio MCP Server 的解析错误、Tool list failed 或启动失败。

## 先定位故障层

- 进程启动失败：核对 stderr 中的路径、权限和依赖问题；不要先判定为 JSON 解析失败。
- 协议流解析失败：核对 stdout 是否混有普通日志、banner、截断消息和非法编码。
- JSON 合法但方法失败：按实际 MCP 版本核对生命周期与方法 Schema（旧版 initialize 与新版自描述请求不能混用）。

## 私有合成捕获的基础筛查

只用隔离测试实例、无真实数据的已授权请求。用受信客户端分别捕获 stdout 和 stderr 的原始字节，放在只有当前账户可访问的私有目录。不要将生产日志、凭据、私人路径或业务结果上传；捕获结束后再校验，不要在文件仍写入时判断。以下路径仅示意：

macOS / Linux：

```bash
python3 mcp-stdout-validator.py --version
python3 mcp-stdout-validator.py "/path/to/private-test/stdout.log"
```

Windows PowerShell：

```powershell
python .\mcp-stdout-validator.py --version
python .\mcp-stdout-validator.py "C:\path\to\private-test\stdout.log"
```

确保捕获方式保留原始字节，不使用文本重编码或复制终端。2.0 校验器只读本地文件、不联网、不启动 Server，不回显日志正文、路径或异常原文；失败仅打印行号及固定分类。已存在的私有日志仍需要访问控制和保留策略。

- 退出码 0：非空且通过基础 UTF-8、分帧、JSON 和 MCP envelope 校验；不等于生命周期、授权或业务成功。
- 退出码 1：空/空白、未终止帧、结构或本地大小限制失败（8 MiB 单行、64 MiB 总量，不是协议限额）。
- 退出码 2：参数或文件处理错误。

合法的 error 消息也可能通过。若 Server 仍在运行但捕获为空，应核实是否发了正确版本的请求，再捕获；不能认定健康，也不能直接认定故障。分别验证请求响应关联、目标协议 Schema 和权限，在私有环境清理捕获文件。

2026-12-29：2.0 双语下载脚本各通过 31 项本地合成回归（共 62），不是生产 Server 实测。

完整说明：[MCP Parse Error](https://www.xbstack.com/ai/mcp-json-rpc-parse-error/?utm_source=github&utm_medium=referral&utm_campaign=mcp_parse_error_fix&utm_content=diagnostic_readme)；[English](https://www.xbstack.com/en/ai/mcp-json-rpc-parse-error/?utm_source=github&utm_medium=referral&utm_campaign=mcp_parse_error_fix&utm_content=diagnostic_readme)。
