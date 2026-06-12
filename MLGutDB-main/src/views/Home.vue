<template>
  <div class="home">
    <Header />
    <BannerSearch />
    <DataStats />
    <WorldMap />
    <Resources />

  </div>
</template>

<script>
import Header from '@/components/Header.vue'
import BannerSearch from '@/components/BannerSearch.vue'
import DataStats from '@/components/DataStats.vue'
import WorldMap from '@/components/WorldMap.vue'
import Resources from '@/components/Resources.vue'


export default {
  name: 'Home',
  components: {
    Header,
    BannerSearch,
    DataStats,
    WorldMap,
    Resources
  }
}
</script>