# Railway 部署指南

## 快速部署步骤

### 1. 准备代码
确保以下文件已推送到 GitHub：
- `app.py` - 主程序
- `Dockerfile` - Docker 配置
- `requirements.txt` - Python 依赖
- `templates/index.html` - 前端页面

### 2. 连接 Railway

1. 访问 [railway.app](https://railway.app)
2. 使用 GitHub 账号登录
3. 点击 "New Project"
4. 选择 "Deploy from GitHub repo"
5. 选择您的仓库

### 3. 配置环境变量（重要）

在 Railway 控制台：
- 进入项目 → Variables
- 添加变量：
  - `PORT` = `5000`

### 4. 部署

Railway 会自动检测 Dockerfile 并部署。

部署成功后，会获得一个访问地址，例如：
```
https://your-app.up.railway.app
```

---

## 更新代码

修改代码后推送到 GitHub，Railway 会自动重新部署：

```bash
git add .
git commit -m "更新功能"
git push
```

---

## 常见问题

### 问题1：502 错误（申请未响应）
**原因**：端口配置不正确
**解决**：确保 `app.py` 使用 `PORT` 环境变量

### 问题2：部署失败
**原因**：缺少依赖或配置错误
**解决**：检查 `requirements.txt` 和 `Dockerfile`

### 问题3：调试器警告
**原因**：生产环境开启了 debug 模式
**解决**：确保 `app.run(debug=False, ...)`

---

## 文件说明

| 文件 | 用途 |
|------|------|
| `Dockerfile` | 定义容器镜像 |
| `requirements.txt` | Python 依赖列表 |
| `app.py` | 主程序 |
| `templates/index.html` | 前端页面 |

---

## 登录信息

默认登录账号：
- 用户名: `admin`
- 密码: `admin123`

**建议部署后立即修改密码！**
