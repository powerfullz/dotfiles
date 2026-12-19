# dotfiles（chezmoi）

用 [chezmoi](https://www.chezmoi.io/) 管理的个人配置。仓库里只保存模板和变量名，API key 等密钥保存在 Bitwarden，由 chezmoi 在渲染模板时取出，写到本机生成文件里，不进入 Git。

## 目录概览

- `dot_zshrc.tmpl`、`dot_zimrc`：shell
- `dot_config/opencode/private_opencode.jsonc.tmpl`：opencode 配置模板（权限 600），provider 和模型直接在这里逐项列出
- `.chezmoidata/`：各机器共享的数据（偏好、skills 等）
- `.chezmoiignore`：排除机器本地状态和密钥文件
- `dot_config/`、`dot_local/`、`.chezmoitemplates/` 等：其余应用配置

## 日常使用

```bash
chezmoi diff              # 查看将要改什么
chezmoi apply             # 应用全部配置
chezmoi apply ~/.zshrc    # 只应用某个目标
chezmoi edit ~/.zshrc     # 编辑源文件
```

机器身份在 `~/.config/chezmoi/chezmoi.toml` 的 `data.host`，由 `.chezmoi.toml.tmpl` 在 `chezmoi init` 时询问生成。

## 密钥管理（Bitwarden）

### 约定

- Bitwarden 里的文件夹：`chezmoi`
- 每个 API key 单独一条**登录**类型条目：
  - 条目名：环境变量名本身，例如 `UUAPI_API_KEY`
  - 密码字段：API key 本身
  - 用户名、URL 留空
- 模型 provider 和对应的 API key 条目名直接写在 `dot_config/opencode/private_opencode.jsonc.tmpl` 里（如 `UUAPI_API_KEY`、`SSS_API_KEY`、`AGENT2API_KEY`）。

模板通过 chezmoi 原生的 `bitwarden` 函数按条目名取密码：

```gotemplate
{{ (bitwarden "item" "UUAPI_API_KEY").login.password | toJson }}
```

渲染后的密钥只写入本机目标文件（如 `~/.config/opencode/opencode.jsonc`，权限 600），不会出现在仓库里。`private_` 前缀只控制权限，不代表内容被加密，密钥不要写进任何源文件。

`chezmoi apply` 渲染这些模板时需要 Bitwarden 解锁。`~/.config/chezmoi/chezmoi.toml` 里配置了：

```toml
[bitwarden]
    unlock = "auto"
```

未设置 `BW_SESSION` 时，chezmoi 会让 `bw` 统一解锁一次、所有模板共用会话，渲染完再自动锁回，所以只需要输入一次主密码：

```bash
chezmoi apply ~/.config/opencode/opencode.jsonc
```

如果已经在当前 shell 里 `export BW_SESSION="$(bw unlock --raw)"`，chezmoi 会直接使用它，不再询问。

### 新增或轮换 API key

1. 在 Bitwarden 的 `chezmoi` 文件夹里新建登录条目 `<变量名>`，把密钥填进密码字段；轮换时直接改对应条目的密码字段。
2. 如果是新 provider，直接在 `dot_config/opencode/private_opencode.jsonc.tmpl` 的 `providers` 里添加配置，并在 `settings.apiKey` 引入对应 Bitwarden 条目。
3. 执行 `chezmoi apply ~/.config/opencode/opencode.jsonc`，按提示输入一次主密码解锁。

### 从旧的本机明文批量导入 Bitwarden

旧机器上的 `~/.config/opencode/service.json` 如果还有 `env` 块，可以用 `bw` CLI 导入：按上面的约定在 `chezmoi` 文件夹里为每个变量创建 `<变量名>` 登录条目即可。导入后建议清掉旧明文文件，或确认它已在 `.chezmoiignore` 中且权限为 600。

### Context7

Context7 MCP 使用 OAuth，不在 Bitwarden 存密钥：

- 模板里的地址是 `https://mcp.context7.com/mcp/oauth`，并带 `"oauth": {}`
- 每台机器首次使用执行一次 `opencode mcp auth context7` 完成授权，token 由 opencode 在本机保存和刷新

### 不纳入 Bitwarden 的凭证

这些由工具自己管理，换机器时重新登录即可，且已在 `.chezmoiignore` 或机器本地状态里：

- `~/.local/share/opencode/auth.json`（`opencode auth login`）
- `~/.config/opencode/service.json`（opencode 后台服务状态）
- `~/.dsh/.credentials.yaml`
- `~/.config/gh/hosts.yml`
- Git 凭据（系统 keyring）

## 新机器初始化

```bash
chezmoi init --apply <本仓库地址>
bw config server https://vw.nightcity.pub   # 如尚未配置
bw login
chezmoi apply
opencode mcp auth context7
```
