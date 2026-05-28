app/
├── main.py                # 启动入口
│
├── api/                   # Controller 层
│   └── chat_controller.py
│
├── services/              # Service 层
│   └── chat_service.py
│
├── dao/                   # DAO 层
│   └── message_dao.py
│
├── models/                # Entity（数据库模型）
│   └── message.py
│
├── schemas/               # DTO（接口模型）
│   └── chat_dto.py
│
├── core/                  # 配置
│   └── config.py