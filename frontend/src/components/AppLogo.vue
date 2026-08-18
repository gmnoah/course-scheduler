<template>
  <div class="app-logo-wrapper" :style="{ gap: `${gap}px` }">
    <div class="logo-icon-box" :style="{ width: `${size}px`, height: `${size}px` }">
      <svg
        :width="size"
        :height="size"
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        class="logo-svg"
      >
        <defs>
          <linearGradient id="logo-bg-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#3b82f6" />
            <stop offset="50%" stop-color="#2563eb" />
            <stop offset="100%" stop-color="#1d4ed8" />
          </linearGradient>
          <linearGradient id="logo-accent-grad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#38bdf8" />
            <stop offset="100%" stop-color="#34d399" />
          </linearGradient>
          <filter id="logo-shadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#1e3a8a" flood-opacity="0.25" />
          </filter>
        </defs>
        
        <!-- 外层圆角卡片底座 -->
        <rect width="48" height="48" rx="12" fill="url(#logo-bg-grad)" filter="url(#logo-shadow)" />
        
        <!-- 课表网格底纹 (智能调度矩阵) -->
        <rect x="9" y="11" width="13" height="10" rx="2.5" fill="#ffffff" fill-opacity="0.2" />
        <rect x="26" y="11" width="13" height="10" rx="2.5" fill="#ffffff" fill-opacity="0.35" />
        <rect x="9" y="25" width="13" height="13" rx="2.5" fill="#ffffff" fill-opacity="0.35" />
        <rect x="26" y="25" width="13" height="13" rx="2.5" fill="url(#logo-accent-grad)" fill-opacity="0.95" />
        
        <!-- 智能火花/排课连接线 -->
        <path d="M15.5 21V25" stroke="#ffffff" stroke-width="2" stroke-linecap="round" />
        <path d="M22 16H26" stroke="#ffffff" stroke-width="2" stroke-linecap="round" />
        <path d="M32.5 21V25" stroke="#ffffff" stroke-width="2" stroke-linecap="round" />
        <path d="M22 31.5H26" stroke="#ffffff" stroke-width="2" stroke-linecap="round" />
        
        <!-- 学士帽顶标 (高校院系象征) -->
        <path
          d="M24 7L38 13.5L24 20L10 13.5L24 7Z"
          fill="#ffffff"
          stroke="#1e3a8a"
          stroke-width="1"
          stroke-linejoin="round"
        />
        <path d="M34 16V22.5C34 23.5 33 24 32 24" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round" />
        <circle cx="32" cy="24.5" r="1.5" fill="#facc15" />
      </svg>
    </div>

    <div v-if="showText" class="logo-text-box">
      <div class="logo-title" :style="{ fontSize: `${fontSize}px`, color: textColor }">
        {{ title }}
      </div>
      <div v-if="subtitle" class="logo-subtitle" :style="{ color: subTextColor }">
        {{ subtitle }}
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  size: { type: Number, default: 36 },
  gap: { type: Number, default: 10 },
  showText: { type: Boolean, default: true },
  title: { type: String, default: '智能排课系统' },
  subtitle: { type: String, default: 'SMART SCHEDULER' },
  fontSize: { type: Number, default: 16 },
  textColor: { type: String, default: '#ffffff' },
  subTextColor: { type: String, default: 'rgba(255,255,255,0.65)' },
})
</script>

<style scoped>
.app-logo-wrapper {
  display: flex;
  align-items: center;
  user-select: none;
}

.logo-icon-box {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.logo-svg {
  display: block;
}

.logo-text-box {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.logo-title {
  font-weight: 700;
  letter-spacing: -0.01em;
}

.logo-subtitle {
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.08em;
  margin-top: 1px;
}
</style>
