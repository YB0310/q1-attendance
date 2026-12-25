<template>
  <view class="page">
    <view class="hero">
      <view class="hero-title">打卡信息处理 · 缺卡分析</view>
      <view class="hero-sub">数据源：{{ sourceLabel }} · 2026-08-24</view>
    </view>

    <view class="cards">
      <view class="card"><view class="num">{{ ratio.am }}</view><view class="lbl">上午缺卡</view></view>
      <view class="card"><view class="num">{{ ratio.pm }}</view><view class="lbl">下午缺卡</view></view>
      <view class="card"><view class="num">{{ branches.length }}</view><view class="lbl">分公司数</view></view>
      <view class="card"><view class="num">{{ totalMissing }}</view><view class="lbl">缺卡人次</view></view>
    </view>

    <view class="panel">
      <view class="panel-head">
        <text class="panel-title">分公司缺卡排行</text>
        <text class="panel-tip">蓝色上午 / 浅蓝全天</text>
      </view>
      <view v-for="b in branches" :key="b.name" class="bar-row">
        <view class="bar-name">{{ b.name }}</view>
        <view class="bar-track">
          <view class="bar-fill" :style="{ width: barWidth(b.total) }"></view>
          <view class="bar-am" :style="{ width: barWidth(b.am) }"></view>
        </view>
        <view class="bar-val">{{ b.total }}</view>
      </view>
      <view v-if="!branches.length" class="empty">暂无数据，请先上传四份 Excel</view>
    </view>

    <view class="panel">
      <view class="panel-head"><text class="panel-title">上下午分布</text></view>
      <view class="ratio-bar">
        <view class="ratio-am" :style="{ width: amPercent + '%' }"></view>
        <view class="ratio-pm" :style="{ width: (100 - amPercent) + '%' }"></view>
      </view>
      <view class="ratio-legend">
        <text>上午 {{ ratio.am }}（{{ amPercent }}%）</text>
        <text>下午 {{ ratio.pm }}（{{ 100 - amPercent }}%）</text>
      </view>
    </view>

    <view class="actions">
      <button class="btn primary" @tap="goRecords">查看缺卡明细筛选</button>
      <button class="btn" @tap="loadData">刷新数据</button>
      <!-- #ifdef MP-WEIXIN -->
      <button class="btn" @tap="pickAndUpload">从聊天选择四份 Excel 上传</button>
      <!-- #endif -->
    </view>

    <view class="foot">四端同构：微信小程序 / H5 / Android / 桌面 exe</view>
  </view>
</template>

<script>
import config from '../../common/config.js';
import { fetchCharts, uploadFiles } from '../../common/api.js';

export default {
  data() {
    return {
      branches: [],
      ratio: { am: 0, pm: 0 },
      byDate: [],
      sourceLabel: config.USE_MOCK ? '离线演示数据' : 'MySQL 业务库'
    };
  },
  computed: {
    totalMissing() { return Number(this.ratio.am || 0) + Number(this.ratio.pm || 0); },
    maxTotal() { return Math.max(1, ...this.branches.map(b => Number(b.total || 0))); },
    amPercent() {
      const t = this.totalMissing;
      return t ? Math.round((Number(this.ratio.am || 0) / t) * 100) : 50;
    }
  },
  onShow() { this.loadData(); },
  methods: {
    barWidth(v) { return Math.round((Number(v || 0) / this.maxTotal) * 100) + '%'; },
    loadData() {
      fetchCharts().then(res => {
        const d = res.data || {};
        this.branches = (d.by_branch || []).map(x => ({
          name: x.name, am: Number(x.am), pm: Number(x.pm), total: Number(x.total)
        }));
        this.ratio = { am: Number(d.ratio && d.ratio.am || 0), pm: Number(d.ratio && d.ratio.pm || 0) };
        this.byDate = d.by_date || [];
        this.sourceLabel = res.message === 'offline-mock' || config.USE_MOCK ? '离线演示数据' : 'MySQL 业务库';
      }).catch(e => uni.showToast({ title: e.message, icon: 'none' }));
    },
    goRecords() { uni.navigateTo({ url: '/pages/records/records' }); },
    // #ifdef MP-WEIXIN
    pickAndUpload() {
      const self = this;
      uni.chooseMessageFile({
        count: 4,
        type: 'file',
        extension: ['xlsx', 'xls'],
        success(res) {
          const files = res.tempFiles || [];
          if (files.length < 4) {
            uni.showToast({ title: '请一次选择全部 4 份 Excel', icon: 'none' });
            return;
          }
          const map = {};
          files.forEach(f => {
            const n = f.name || '';
            if (n.indexOf('全员') >= 0) map.emp = f.path;
            else if (n.indexOf('打卡') >= 0) map.punch = f.path;
            else if (n.indexOf('请假') >= 0) map.leave = f.path;
            else if (n.indexOf('出差') >= 0) map.trip = f.path;
          });
          if (!map.emp || !map.punch || !map.leave || !map.trip) {
            uni.showToast({ title: '需包含全员/打卡/请假/出差四份文件', icon: 'none' });
            return;
          }
          uni.showLoading({ title: '上传计算中...' });
          uploadFiles(map).then(() => {
            uni.hideLoading();
            uni.showToast({ title: '计算完成', icon: 'success' });
            self.loadData();
          }).catch(e => {
            uni.hideLoading();
            uni.showModal({ title: '上传失败', content: e.message, showCancel: false });
          });
        }
      });
    }
    // #endif
  }
};
</script>

<style scoped>
.page { min-height: 100vh; padding: 24rpx; background: #F4F6FA; box-sizing: border-box; }
.hero { background: linear-gradient(120deg, #1677FF, #0958D9); border-radius: 20rpx; padding: 32rpx; color: #fff; }
.hero-title { font-size: 38rpx; font-weight: 700; }
.hero-sub { font-size: 24rpx; opacity: .85; margin-top: 10rpx; }
.cards { display: flex; flex-wrap: wrap; margin-top: 22rpx; }
.card { width: calc(50% - 11rpx); margin: 0 11rpx 22rpx 0; background: #fff; border-radius: 16rpx; padding: 26rpx; box-shadow: 0 2rpx 10rpx rgba(0,0,0,.04); }
.card .num { font-size: 48rpx; font-weight: 700; color: #1677FF; }
.card .lbl { font-size: 24rpx; color: #666; margin-top: 6rpx; }
.panel { background: #fff; border-radius: 16rpx; padding: 24rpx; margin-bottom: 22rpx; }
.panel-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20rpx; }
.panel-title { font-size: 30rpx; font-weight: 700; color: #1F2937; }
.panel-tip { font-size: 22rpx; color: #999; }
.bar-row { display: flex; align-items: center; margin: 14rpx 0; }
.bar-name { width: 110rpx; font-size: 24rpx; color: #374151; }
.bar-track { flex: 1; height: 26rpx; background: #EEF2F7; border-radius: 13rpx; overflow: hidden; position: relative; }
.bar-fill { height: 100%; background: #91CAFF; border-radius: 13rpx; }
.bar-am { height: 100%; background: #1677FF; position: absolute; left: 0; top: 0; border-radius: 13rpx; }
.bar-val { width: 70rpx; text-align: right; font-size: 24rpx; color: #374151; font-weight: 600; }
.ratio-bar { display: flex; height: 30rpx; border-radius: 15rpx; overflow: hidden; }
.ratio-am { background: #1677FF; }
.ratio-pm { background: #FA8C16; }
.ratio-legend { display: flex; justify-content: space-between; font-size: 24rpx; color: #666; margin-top: 14rpx; }
.actions { margin-top: 10rpx; }
.btn { margin-bottom: 16rpx; border-radius: 12rpx; font-size: 28rpx; }
.btn.primary { background: #1677FF; color: #fff; }
.empty { font-size: 24rpx; color: #999; text-align: center; padding: 30rpx 0; }
.foot { text-align: center; font-size: 22rpx; color: #999; padding: 20rpx 0; }
</style>
