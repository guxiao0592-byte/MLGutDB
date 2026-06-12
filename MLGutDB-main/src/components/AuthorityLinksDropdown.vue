<template>
  <el-dropdown
    v-if="links.length"
    class="authority-links-dropdown"
    trigger="click"
    @command="openLink"
  >
    <el-button
      :type="buttonType"
      :size="size"
      :plain="plain"
      :class="['authority-trigger', { 'icon-only': iconOnly }]"
      :title="text"
      @click.native.stop.prevent
    >
      <i class="el-icon-link"></i>
      <span v-if="!iconOnly">{{ text }}</span>
      <i v-if="!iconOnly" class="el-icon-arrow-down el-icon--right"></i>
    </el-button>
    <el-dropdown-menu slot="dropdown">
      <el-dropdown-item
        v-for="link in links"
        :key="link.key"
        :command="link.url"
      >
        {{ link.label }}
      </el-dropdown-item>
    </el-dropdown-menu>
  </el-dropdown>
</template>

<script>
import { buildAuthorityLinks } from '@/utils/authorityLinks'

export default {
  name: 'AuthorityLinksDropdown',
  props: {
    taxid: {
      type: [Number, String],
      default: null
    },
    canonicalName: {
      type: String,
      default: ''
    },
    originalName: {
      type: String,
      default: ''
    },
    text: {
      type: String,
      default: '权威数据库'
    },
    size: {
      type: String,
      default: 'mini'
    },
    buttonType: {
      type: String,
      default: 'primary'
    },
    plain: {
      type: Boolean,
      default: true
    },
    iconOnly: {
      type: Boolean,
      default: false
    }
  },
  computed: {
    links() {
      return buildAuthorityLinks({
        taxid: this.taxid,
        canonicalName: this.canonicalName,
        originalName: this.originalName
      })
    }
  },
  methods: {
    openLink(url) {
      if (url) {
        window.open(url, '_blank', 'noopener')
      }
    }
  }
}
</script>

<style scoped>
.authority-trigger {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.authority-trigger.icon-only {
  padding: 0;
  border: none;
  background: transparent;
  color: #2f6c9f;
}
</style>
