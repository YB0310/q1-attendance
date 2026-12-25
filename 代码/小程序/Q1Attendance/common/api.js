// Q1 统一接口封装：真实后端 + Mock 降级（断网也能演示）
import config from './config.js';

const MOCK_CHARTS = {
  by_branch: [
    { name: '滑县', am: 117, pm: 108, total: 159 },
    { name: '汤阴', am: 117, pm: 117, total: 138 },
    { name: '东区', am: 96, pm: 111, total: 135 },
    { name: '内黄', am: 90, pm: 84, total: 114 },
    { name: '铁西', am: 72, pm: 93, total: 111 },
    { name: '林州', am: 45, pm: 57, total: 69 },
    { name: '安阳县', am: 42, pm: 51, total: 66 }
  ],
  by_date: [{ d: '2026-08-24', am: 735, pm: 753 }],
  ratio: { am: 735, pm: 753 }
};

const MOCK_RECORDS = [
  { 分公司: '滑县', 员工ID: 'AY100033', 日期: '2026-08-24', 上午是否缺卡: '是', 下午是否缺卡: '否' },
  { 分公司: '汤阴', 员工ID: 'AY100048', 日期: '2026-08-24', 上午是否缺卡: '否', 下午是否缺卡: '是' },
  { 分公司: '东区', 员工ID: 'AY100102', 日期: '2026-08-24', 上午是否缺卡: '是', 下午是否缺卡: '是' }
];

function request(path, data = {}) {
  if (config.USE_MOCK) {
    return Promise.resolve({ code: 0, message: 'mock', data: path.indexOf('charts') >= 0 ? MOCK_CHARTS : { total: MOCK_RECORDS.length, rows: MOCK_RECORDS } });
  }
  const query = Object.keys(data).filter(k => data[k] !== '' && data[k] != null)
    .map(k => encodeURIComponent(k) + '=' + encodeURIComponent(data[k])).join('&');
  const url = config.BASE_URL + path + (query ? '?' + query : '');
  return new Promise((resolve, reject) => {
    uni.request({
      url,
      method: 'GET',
      timeout: 8000,
      success(res) {
        if (res.statusCode === 200 && res.data && res.data.code === 0) {
          resolve(res.data);
        } else {
          reject(new Error('服务返回异常：' + (res.data && res.data.message || res.statusCode)));
        }
      },
      fail(err) {
        // 网络不可用时自动降级到 Mock，保证演示不中断
        resolve({ code: 0, message: 'offline-mock', data: path.indexOf('charts') >= 0 ? MOCK_CHARTS : { total: MOCK_RECORDS.length, rows: MOCK_RECORDS } });
      }
    });
  });
}

export function fetchCharts(batchId) {
  return request('/api/charts', batchId ? { batch_id: batchId } : {});
}

export function fetchRecords(params) {
  return request('/api/records', params || {});
}

export function fetchBatches() {
  if (config.USE_MOCK) return Promise.resolve({ code: 0, data: [{ id: 1, created_at: '2026-08-24 10:00:00', row_count: 1200 }] });
  return request('/api/batches');
}

// 小程序端：从聊天会话选择四个 Excel 上传；H5/APP 端：可从本地选择
export function uploadFiles(fileMap, onProgress) {
  if (config.USE_MOCK) return Promise.resolve({ code: 0, message: '演示模式未实际上传', data: {} });
  return new Promise((resolve, reject) => {
    const task = uni.uploadFile({
      url: config.BASE_URL + '/api/analyze',
      files: Object.keys(fileMap).map(key => ({ name: key, uri: fileMap[key] })),
      success(res) {
        try {
          const body = JSON.parse(res.data);
          if (body.code === 0) resolve(body);
          else reject(new Error(body.message || '上传失败'));
        } catch (e) { reject(new Error('服务响应解析失败')); }
      },
      fail(err) { reject(new Error(err.errMsg || '上传失败')); }
    });
    if (task && task.onProgressUpdate) {
      task.onProgressUpdate(p => onProgress && onProgress(p.progress));
    }
  });
}
