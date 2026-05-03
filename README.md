# 🌸 花语百科 (FlowerPedia)

一个极简风格的花卉百科网站，支持中英文双语浏览、花卉搜索、用户上传与社交互动。

## 功能

- 🔍 **花卉搜索** — 输入花名即时检索，百度百科自动补全信息
- 📖 **双语百科** — 中英文名称 + 拉丁学名 + 花语 + 详细描述
- 📷 **用户上传** — 注册用户可上传花卉照片/视频，附拍摄时间、地点、留言
- ❤️ **社交互动** — 点赞、浏览计数、评论系统
- 📱 **响应式设计** — 手机端双列自适应布局
- 📄 **分页浏览** — 首页每页 15 张卡片

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | Python Flask |
| 数据库 | SQLite |
| 前端 | HTML + CSS + JavaScript（原生，无框架） |
| 图片处理 | Pillow |
| 数据源 | 百度百科 + Wikipedia + Wikimedia Commons |

## 快速启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python app.py
```

浏览器打开 **http://127.0.0.1:5000**

首次启动自动完成：创建数据库 → 填充 31 种花卉 → 多源下载图片。

## 项目结构

```
├── app.py              # Flask 主应用
├── models.py           # 数据库模型
├── seed_data.py        # 31 种花卉种子数据（中英双语）
├── baidu_baike.py      # 百度百科爬虫
├── wikipedia.py        # Wikipedia API 回退
├── image_loader.py     # 多源图片下载器
├── config.py           # 配置文件
├── requirements.txt    # Python 依赖
├── Procfile            # 部署配置
├── static/
│   ├── css/style.css
│   ├── js/app.js
│   └── img/logo.png
├── templates/
│   ├── index.html      # 首页
│   ├── flower.html     # 花卉详情
│   ├── flower_form.html # 添加/编辑花卉
│   ├── upload.html     # 上传照片
│   ├── gallery.html    # 花友画廊
│   ├── login.html      # 登录
│   ├── register.html   # 注册
│   ├── profile.html    # 个人主页
│   └── base.html       # 基础布局
└── uploads/            # 用户上传文件
    ├── images/
    ├── videos/
    ├── thumbnails/
    └── encyclopedia/   # 百科图片缓存
```

## 部署上线

### Render（推荐）

1. 将本项目推送到 GitHub
2. 在 [Render](https://render.com) 创建 New Web Service
3. 连接仓库，Render 自动读取 `Procfile` 和 `requirements.txt`

### VPS / 云服务器

```bash
pip install -r requirements.txt
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

## License

MIT
