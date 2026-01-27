# SQLBot 系统架构文档

## 系统架构图 (Mermaid)

```mermaid
graph TB
    A[用户] --> B[PyQt5 GUI界面]
    B --> C[API客户端]
    C --> D[FastAPI服务器]
    D --> E[SQLBot核心]
    E --> F[SQLite数据库]
    E --> G[大模型API]
    D --> H[聊天历史记录]
    H --> F
    
    B -.-> I[调试控制台]
    C -.-> J[API请求日志]
    D -.-> K[SQL生成器]
    E -.-> L[查询处理器]
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style D fill:#e8f5e8
    style F fill:#fff3e0
    style G fill:#fce4ec
```

## 数据流图 (Mermaid)

```mermaid
graph LR
    A[用户输入自然语言查询] --> B[GUI界面接收查询]
    B --> C[API客户端发送请求]
    C --> D[FastAPI路由处理]
    D --> E[SQLBot分析查询意图]
    E --> F[生成SQL语句]
    F --> G[执行SQL查询]
    G --> H[从SQLite获取数据]
    H --> I[格式化查询结果]
    I --> J[生成自然语言回答]
    J --> K[返回结果给API客户端]
    K --> L[GUI界面显示结果]
    
    E --> M[大模型API交互]
    M --> N[获取查询理解结果]
    N --> F
    
    style A fill:#e3f2fd
    style F fill:#e8f5e8
    style H fill:#fff9c4
    style L fill:#f3e5f5
```

## 系统组件关系图 (Mermaid)

```mermaid
graph BT
    subgraph "前端层"
        A[PyQt5 GUI界面]
        B[APIClient]
    end
    
    subgraph "后端层"
        C[FastAPI服务器]
        D[SQLBot核心引擎]
        E[DBManager]
    end
    
    subgraph "数据层"
        F[SQLite数据库]
        G[示例数据表]
    end
    
    subgraph "外部服务"
        H[大模型API]
    end
    
    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    D --> H
    F --> G
```

## Mind Map (文本形式)

```
SQLBot智能查询系统
├── 核心功能
│   ├── 自然语言处理
│   │   ├── 意图识别
│   │   ├── 关键词匹配
│   │   └── 查询分类
│   ├── SQL生成
│   │   ├── 聚合查询
│   │   ├── 时间查询
│   │   └── 一般查询
│   └── 结果处理
│       ├── 数据格式化
│       ├── 自然语言回答
│       └── 实际数据返回
├── 界面功能
│   ├── 主聊天界面
│   │   ├── 输入区域
│   │   ├── 显示区域
│   │   └── 发送按钮
│   ├── 聊天历史
│   │   ├── 历史记录
│   │   └── 快速访问
│   └── 调试控制台
│       ├── API连接信息
│       └── 请求跟踪
├── 数据管理
│   ├── SQLite数据库
│   ├── 示例数据表
│   │   ├── 产品信息
│   │   ├── 销售数据
│   │   └── 分类信息
│   └── 聊天历史记录
└── 安全机制
    ├── API密钥验证
    │   ├── 硬编码密钥
    │   └── Bearer Token
    └── 请求验证
        ├── 认证检查
        └── 权限控制
```

## 查询处理流程图 (Mermaid)

```mermaid
flowchart TD
    Start([用户发起查询]) --> CheckQuery{检查查询类型}
    
    CheckQuery -->|包含"平均"| AvgQuery[执行AVG聚合查询]
    CheckQuery -->|包含"总"或"总计"| SumQuery[执行SUM聚合查询]
    CheckQuery -->|包含"最高"或"最大"| MaxQuery[执行MAX查询]
    CheckQuery -->|包含"最低"或"最小"| MinQuery[执行MIN查询]
    CheckQuery -->|包含时间关键词| TimeQuery[时间相关查询]
    CheckQuery -->|其他销售相关| SalesQuery[销售数据查询]
    CheckQuery -->|其他| DefaultQuery[默认查询]
    
    AvgQuery --> FormatResult[格式化结果]
    SumQuery --> FormatResult
    MaxQuery --> FormatResult
    MinQuery --> FormatResult
    TimeQuery --> TimeResult[返回相关销售记录]
    SalesQuery --> SalesResult[返回销售数据]
    DefaultQuery --> DefaultResult[返回匹配数据]
    
    TimeResult --> FormatResult
    SalesResult --> FormatResult
    DefaultResult --> FormatResult
    
    FormatResult --> ReturnResult[返回结果给用户]
    
    style Start fill:#c8e6c9
    style ReturnResult fill:#ffcdd2
    style FormatResult fill:#e1bee7
```