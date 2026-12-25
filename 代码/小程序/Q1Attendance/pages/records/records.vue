<template>
  <view class="page">
    <view class="filter">
      <input class="ipt" v-model="keyword" placeholder="员工ID / 分公司关键字" @confirm="reload" />
      <picker mode="selector" :range="branchOptions" @change="onBranch">
        <view class="pick">分公司：{{ branch || '全部' }} ▾</view>
      </picker>
      <picker mode="selector" :range="amOptions" @change="onAm">
        <view class="pick">上午缺卡：{{ am || '全部' }} ▾</view>
      </picker>
      <button class="btn" @tap="reload">查询</button>
    </view>

    <view class="summary">共 {{ total }} 条记录 · 第 {{ page }} 页</view>

    <view v-for="(r, i) in rows" :key="i" class="row">
      <view class="row-top">
        <text class="eid">{{ r['员工ID'] }}</text>
        <text class="branch">{{ r['分公司'] }}</text>
        <text class="date">{{ r['日期'] }}</text>
      </view>
      <view class="row-tags">
        <text class="tag" :class="r['上午是否缺卡'] === '是' ? 'bad' : 'ok'">上午{{ r['上午是否缺卡'] === '是' ? '缺卡' : '正常' }}</text>
        <text class="tag" :class="r['下午是否缺卡'] === '是' ? 'bad' : 'ok'">下午{{ r['下午是否缺卡'] === '是' ? '缺卡' : '正常' }}</text>
      </view>
    </view>
    <view v-if="!rows.length" class="empty">暂无符合条件的记录</view>

    <view class="pager">
      <button class="btn" :disabled="page <= 1" @tap="go(-1)">上一页</button>
      <button class="btn" :disabled="rows.length < size" @tap="go(1)">下一页</button>
    </view>
  </view>
</template>

<script>
import { fetchRecords, fetchCharts } from '../../common/api.js';

export default {
  data() {
    return {
      rows: [], total: 0, page: 1, size: 20,
      keyword: '', branch: '', am: '',
      branchOptions: ['全部', '滑县', '汤阴', '东区', '内黄', '铁西', '林州', '安阳县', '网络', '财务', '市场', '政企', '综合', '客服', '工会', '党建', '人力', '纪办', '商客', '数智', '工建', '管理层'],
      amOptions: ['全部', '是', '否']
    };
  },
  onLoad() { this.reload(); fetchCharts().then(r => {
    const names = (r.data.by_branch || []).map(x => x.name);
    if (names.length) this.branchOptions = ['全部'].concat(names);
  }).catch(() => {}); },
  methods: {
    onBranch(e) { this.branch = this.branchOptions[e.detail.value] === '全部' ? '' : this.branchOptions[e.detail.value]; this.reload(); },
    onAm(e) { this.am = this.amOptions[e.detail.value] === '全部' ? '' : this.amOptions[e.detail.value]; this.reload(); },
    reload() {
      this.page = 1;
      fetchRecords({ branch: this.branch, am: this.am, keyword: this.keyword, page: this.page, size: this.size })
        .then(res => { this.rows = (res.data && res.data.rows) || []; this.total = (res.data && res.data.total) || 0; })
        .catch(e => uni.showToast({ title: e.message, icon: 'none' }));
    },
    go(delta) {
      const next = this.page + delta;
      if (next < 1) return;
      this.page = next;
      fetchRecords({ branch: this.branch, am: this.am, keyword: this.keyword, page: this.page, size: this.size })
        .then(res => { this.rows = (res.data && res.data.rows) || []; this.total = (res.data && res.data.total) || 0; });
    }
  }
};
</script>

<style scoped>
.page { min-height: 100vh; padding: 20rpx; background: #F4F6FA; }
.filter { background: #fff; border-radius: 14rpx; padding: 20rpx; }
.ipt { background: #F4F6FA; border-radius: 10rpx; padding: 14rpx 20rpx; font-size: 26rpx; margin-bottom: 14rpx; }
.pick { background: #F4F6FA; border-radius: 10rpx; padding: 14rpx 20rpx; font-size: 26rpx; margin-bottom: 14rpx; color: #374151; }
.btn { font-size: 26rpx; border-radius: 10rpx; background: #1677FF; color: #fff; }
.summary { font-size: 24rpx; color: #666; margin: 18rpx 6rpx; }
.row { background: #fff; border-radius: 14rpx; padding: 20rpx; margin-bottom: 14rpx; }
.row-top { display: flex; justify-content: space-between; font-size: 26rpx; }
.eid { color: #1677FF; font-weight: 700; }
.branch { color: #374151; }
.date { color: #999; font-size: 24rpx; }
.row-tags { margin-top: 14rpx; }
.tag { display: inline-block; font-size: 22rpx; padding: 6rpx 16rpx; border-radius: 8rpx; margin-right: 12rpx; }
.tag.bad { background: #FFF1E6; color: #D46B08; }
.tag.ok { background: #E8F7EE; color: #237804; }
.empty { text-align: center; color: #999; font-size: 26rpx; padding: 60rpx 0; }
.pager { display: flex; gap: 20rpx; margin-top: 20rpx; }
</style>
