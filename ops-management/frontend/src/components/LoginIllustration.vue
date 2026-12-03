<template>
  <svg class="login-illustration" viewBox="0 0 640 520" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="login illustration">
    <defs>
      <linearGradient id="li-p1t" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#E6F5F1" /><stop offset="1" stop-color="#C3E9DF" />
      </linearGradient>
      <linearGradient id="li-p1s" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#C3E9DF" /><stop offset="1" stop-color="#A4DCCE" />
      </linearGradient>
      <linearGradient id="li-p2t" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#BEE7DC" /><stop offset="1" stop-color="#8AD3C1" />
      </linearGradient>
      <linearGradient id="li-p2s" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#8AD3C1" /><stop offset="1" stop-color="#5FBBA8" />
      </linearGradient>
      <linearGradient id="li-p3t" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#95D5C4" /><stop offset="1" stop-color="#4A9D8F" />
      </linearGradient>
      <linearGradient id="li-p3s" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#4A9D8F" /><stop offset="1" stop-color="#2F7F72" />
      </linearGradient>
      <linearGradient id="li-screen" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#F1FAF7" /><stop offset="1" stop-color="#D9EFE8" />
      </linearGradient>
      <linearGradient id="li-screen-border" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#8CCDBD" /><stop offset="1" stop-color="#438E80" />
      </linearGradient>
      <linearGradient id="li-cloud" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#72C4B4" /><stop offset="1" stop-color="#2F8E7E" />
      </linearGradient>
      <linearGradient id="li-card" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.92" /><stop offset="1" stop-color="#D9EFE8" stop-opacity="0.78" />
      </linearGradient>
      <radialGradient id="li-halo" cx="50%" cy="50%" r="50%">
        <stop offset="0" stop-color="#A9DCCF" stop-opacity="0.5" /><stop offset="1" stop-color="#A9DCCF" stop-opacity="0" />
      </radialGradient>
      <filter id="li-shadow" x="-40%" y="-40%" width="180%" height="180%">
        <feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#6FB3A2" flood-opacity="0.32" />
      </filter>
      <filter id="li-glow" x="-60%" y="-60%" width="220%" height="220%">
        <feGaussianBlur stdDeviation="9" />
      </filter>
    </defs>

    <!-- 背景光晕 -->
    <ellipse cx="320" cy="310" rx="250" ry="190" fill="url(#li-halo)" />

    <!-- 层叠平台：底层 -->
    <g filter="url(#li-shadow)">
      <polygon points="320,297.5 505,390 320,482.5 135,390" fill="url(#li-p1t)" />
      <polygon points="505,390 505,404 320,496.5 320,482.5" fill="url(#li-p1s)" />
      <polygon points="135,390 135,404 320,496.5 320,482.5" fill="#D0E9E1" />
    </g>
    <!-- 中层 -->
    <g>
      <polygon points="320,280.5 475,358 320,435.5 165,358" fill="url(#li-p2t)" />
      <polygon points="475,358 475,374 320,451.5 320,435.5" fill="url(#li-p2s)" />
      <polygon points="165,358 165,374 320,451.5 320,435.5" fill="#A8DCCE" />
    </g>
    <!-- 顶层（发光） -->
    <polygon points="320,263.5 445,326 320,388.5 195,326" fill="#79C2B1" opacity="0.5" filter="url(#li-glow)" />
    <g>
      <polygon points="320,263.5 445,326 320,388.5 195,326" fill="url(#li-p3t)" />
      <polygon points="445,326 445,344 320,406.5 320,388.5" fill="url(#li-p3s)" />
      <polygon points="195,326 195,344 320,406.5 320,388.5" fill="#6CBBA9" />
    </g>

    <!-- 笔记本电脑 -->
    <g filter="url(#li-shadow)">
      <!-- 屏幕外框 -->
      <polygon points="297,199 388,244 388,331 297,286" fill="url(#li-screen-border)" />
      <!-- 屏幕显示区 -->
      <polygon points="303,209 382,248 382,321 303,282" fill="url(#li-screen)" />
      <!-- 屏幕内仪表盘卡片 -->
      <polygon points="309,218 339,233 339,253 309,238" fill="#FFFFFF" opacity="0.95" />
      <polygon points="309,218 339,233 339,237 309,222" fill="#438E80" opacity="0.28" />
      <polygon points="345,236 375,251 375,271 345,256" fill="#FFFFFF" opacity="0.95" />
      <polygon points="345,236 375,251 375,255 345,240" fill="#438E80" opacity="0.28" />
      <!-- 屏幕内折线 -->
      <path d="M312 262 L326 269 L340 262 L354 276 L372 285" stroke="#4A9D8F" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" fill="none" />
      <circle cx="354" cy="276" r="2.8" fill="#4A9D8F" />
      <polygon points="309,268 375,300 375,314 309,282" fill="#FFFFFF" opacity="0.85" />
      <path d="M314 278 L330 286 M334 288 L350 296 M354 298 L370 306" stroke="#B4DDD1" stroke-width="2" stroke-linecap="round" />
      <!-- 底座 -->
      <polygon points="300,287.5 385,330 300,372.5 215,330" fill="#E2F2ED" />
      <polygon points="385,330 385,338 300,380.5 300,372.5" fill="#96D2C3" />
      <polygon points="215,330 215,338 300,380.5 300,372.5" fill="#C1E4DA" />
      <!-- 键盘按键 -->
      <g fill="#B9DCD0">
        <polygon points="252,322 274,333 268,336 246,325" />
        <polygon points="280,336 302,347 296,350 274,339" />
        <polygon points="264,314 286,325 280,328 258,317" />
        <polygon points="292,328 314,339 308,342 286,331" />
        <polygon points="276,306 298,317 292,320 270,309" />
      </g>
      <!-- 触控板 -->
      <polygon points="300,352 326,365 313,371 287,358" fill="#C7E6DD" />
      <!-- 摄像头点 -->
      <circle cx="342" cy="267" r="1.6" fill="#FFFFFF" opacity="0.9" />
    </g>

    <!-- 云端安全 -->
    <g filter="url(#li-shadow)">
      <path d="M452 246 A18 18 0 0 1 452 210 A26 26 0 0 1 500 214 A20 20 0 0 1 498 246 Z" fill="url(#li-cloud)" />
      <!-- 锁 -->
      <path d="M467 231 V226 A9 9 0 0 1 485 226 V231" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round" fill="none" />
      <rect x="464" y="230" width="24" height="19" rx="4" fill="#FFFFFF" />
      <circle cx="476" cy="238.5" r="2.2" fill="#2F8E7E" />
      <rect x="475" y="240" width="2" height="5" rx="1" fill="#2F8E7E" />
    </g>

    <!-- 悬浮卡片：日历（左） -->
    <g transform="rotate(-13 118 270)" filter="url(#li-shadow)">
      <rect x="83" y="225" width="70" height="90" rx="10" fill="url(#li-card)" />
      <rect x="100" y="245" width="36" height="32" rx="4" stroke="#5FBBA8" stroke-width="2.4" fill="#FFFFFF" fill-opacity="0.75" />
      <path d="M100 254 H136" stroke="#5FBBA8" stroke-width="2.4" />
      <path d="M108 241 V249 M128 241 V249" stroke="#5FBBA8" stroke-width="2.4" stroke-linecap="round" />
      <g fill="#A4DCCE">
        <rect x="106" y="260" width="7" height="7" rx="1.5" /><rect x="116" y="260" width="7" height="7" rx="1.5" /><rect x="126" y="260" width="7" height="7" rx="1.5" />
        <rect x="106" y="269" width="7" height="7" rx="1.5" /><rect x="116" y="269" width="7" height="7" rx="1.5" />
      </g>
      <rect x="100" y="288" width="24" height="4" rx="2" fill="#B4DDD1" />
    </g>

    <!-- 悬浮卡片：安全（右） -->
    <g transform="rotate(11 548 308)" filter="url(#li-shadow)">
      <rect x="513" y="263" width="70" height="90" rx="10" fill="url(#li-card)" />
      <path d="M548 278 L566 286 V301 C566 313 558 321 548 325 C538 321 530 313 530 301 V286 Z" fill="#FFFFFF" fill-opacity="0.8" stroke="#5FBBA8" stroke-width="2.4" stroke-linejoin="round" />
      <path d="M541 302 L546 307 L556 296" stroke="#438E80" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none" />
      <rect x="536" y="336" width="24" height="4" rx="2" fill="#B4DDD1" />
    </g>

    <!-- 悬浮卡片：云（左下） -->
    <g transform="rotate(-8 132 402)" filter="url(#li-shadow)">
      <rect x="97" y="357" width="70" height="90" rx="10" fill="url(#li-card)" />
      <path d="M116 404 A12 12 0 0 1 116 380 A17 17 0 0 1 148 383 A13 13 0 0 1 147 404 Z" fill="#FFFFFF" fill-opacity="0.8" stroke="#5FBBA8" stroke-width="2.4" />
      <path d="M126 396 A5 5 0 0 1 136 396" stroke="#438E80" stroke-width="2.2" stroke-linecap="round" fill="none" />
      <rect x="112" y="416" width="24" height="4" rx="2" fill="#B4DDD1" />
    </g>
  </svg>
</template>

<script setup lang="ts">
// 纯展示插画，无交互
</script>

<style scoped>
.login-illustration {
  width: 100%;
  height: auto;
  max-width: 640px;
  display: block;
  user-select: none;
}
</style>
