// Q1 打卡信息处理 · 四端统一配置
// 使用说明：
//   1. 电脑本机演示（H5/桌面）：BASE_URL 默认 127.0.0.1:5000
//   2. 手机/微信开发者工具真机演示：改为电脑局域网 IP（当前检测为 10.92.249.1）
//   3. 现场无法连接后端：把 USE_MOCK 改为 true，使用内置演示数据
const LAN_IP = '10.92.249.1';

// #ifdef MP-WEIXIN
const DEFAULT_BASE = 'http://' + LAN_IP + ':5000';
// #endif
// #ifndef MP-WEIXIN
const DEFAULT_BASE = 'http://127.0.0.1:5000';
// #endif

export default {
  USE_MOCK: false,
  BASE_URL: DEFAULT_BASE,
  LAN_URL: 'http://' + LAN_IP + ':5000',
  APP_NAME: 'Q1 打卡信息处理'
};
