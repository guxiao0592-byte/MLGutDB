<template>
  <div class="nodes">
    <Header />
    <div class="main-content" style="padding-top: 100px;">
      <h1>数据网络</h1>
      <p>数据网络页面内容正在开发中...</p>
      <router-link to="/">返回首页</router-link>
    </div>
  </div>
</template>

<script>
import Header from '@/components/Header.vue'

export default {
name: 'Nodes',
components: {
Header
}
}
</script>