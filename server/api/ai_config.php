<?php
// JiaMCL 内置 AI 助手 —— 服务器端配置（只有这里需要填一次 Key，玩家不用填）
// 以智谱 GLM-4-Flash（免费）为例：注册 https://open.bigmodel.cn 后创建 API Key
// 其它 OpenAI 兼容服务（硅基流动 / DeepSeek / Moonshot 等）改 AI_BASE 和 AI_MODEL 即可
define('AI_KEY',   '');                                   // ← 把 Key 填在这两个引号中间
define('AI_BASE',  'https://open.bigmodel.cn/api/paas/v4'); // 接口根地址（不带 /chat/completions）
define('AI_MODEL', 'glm-4-flash');                          // 模型名
define('AI_TIMEOUT', 40);                                   // 秒
