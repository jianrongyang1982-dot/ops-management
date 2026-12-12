<template>
  <div class="login-page">
    <!-- 左侧：品牌 + 插画 + 渐变背景 -->
    <section class="login-visual">
      <header class="login-header">
        <div class="brand">
          <span class="brand-mark">
            <svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true">
              <g stroke="#4A9D8F" stroke-width="2.1" fill="none" stroke-linecap="round">
                <path d="M20 20 L20 8 M20 20 L9 27 M20 20 L31 27 M20 20 L9 13 M20 20 L31 13" />
                <path d="M9 13 L20 8 L31 13 M9 27 L9 13 M31 27 L31 13" opacity="0.55" />
              </g>
              <circle cx="20" cy="8" r="3.2" fill="#4A9D8F" />
              <circle cx="9" cy="13" r="2.6" fill="#7CC4B6" />
              <circle cx="31" cy="13" r="2.6" fill="#7CC4B6" />
              <circle cx="9" cy="27" r="2.6" fill="#7CC4B6" />
              <circle cx="31" cy="27" r="2.6" fill="#7CC4B6" />
              <circle cx="20" cy="20" r="4.6" fill="#4A9D8F" stroke="#fff" stroke-width="1.6" />
            </svg>
          </span>
          <span class="brand-text">
            <strong>{{ t('login.title') }}</strong>
            <small>{{ t('login.subtitle') }}</small>
          </span>
        </div>
      </header>

      <div class="illustration-wrap">
        <LoginIllustration />
      </div>
    </section>

    <!-- 右侧：整块白色背景，登录框整体嵌入其中 -->
    <main class="login-panel">
      <div class="login-card">
        <h1 class="card-title">{{ t('login.welcomeTitle') }}</h1>
        <span class="card-title-line"></span>

        <div class="login-form" @keyup.enter="handleLogin">
          <!-- 账号 -->
          <div class="field">
            <el-icon class="field-icon"><User /></el-icon>
            <input
              ref="userRef"
              v-model="form.usercode"
              class="field-input"
              type="text"
              autocomplete="username"
              :placeholder="t('login.usernamePlaceholder')"
            />
          </div>

          <!-- 密码 -->
          <div class="field">
            <el-icon class="field-icon"><Lock /></el-icon>
            <input
              v-model="form.password"
              class="field-input"
              :type="showPwd ? 'text' : 'password'"
              autocomplete="current-password"
              :placeholder="t('login.passwordPlaceholder')"
            />
            <el-icon class="field-eye" @click="showPwd = !showPwd">
              <component :is="showPwd ? Hide : View" />
            </el-icon>
          </div>

          <!-- 自动登录 / 忘记密码 -->
          <div class="form-extras">
            <el-checkbox v-model="remember">{{ t('login.rememberMe') }}</el-checkbox>
            <a class="forgot-link" href="javascript:;" @click="forgotPwd">{{ t('login.forgotPwd') }}</a>
          </div>

          <button class="login-button" :disabled="loading" @click="handleLogin">
            {{ loading ? t('login.logging') : t('login.loginBtn') }}
          </button>

          <!-- 语言切换（登录框下方） -->
          <div class="lang-switch">
            <button
              v-for="opt in langOptions"
              :key="opt.value"
              type="button"
              class="lang-item"
              :class="{ active: langValue === opt.value }"
              @click="switchLang(opt.value)"
            >{{ opt.label }}</button>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { User, Lock, View, Hide } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api, { setToken } from '../../api'
import { setLocale } from '../../i18n'
import { stage1Hash } from '../../utils/sha256'
import { useUserStore } from '../../stores/user'
import LoginIllustration from '../../components/LoginIllustration.vue'

const { t, locale } = useI18n()
const router = useRouter()
const userStore = useUserStore()
const form = ref({ usercode: '', password: '' })
const loading = ref(false)
const showPwd = ref(false)
const remember = ref(false)
const langValue = ref(locale.value)
const userRef = ref<HTMLInputElement | null>(null)

const langOptions = [
  { value: 'zhCN', label: '简体中文' },
  { value: 'enUS', label: 'English' },
  { value: 'ar', label: 'العربية' },
]

watch(locale, (val) => { langValue.value = val })

onMounted(() => {
  const saved = localStorage.getItem('loginUsercode')
  if (saved) {
    form.value.usercode = saved
    remember.value = true
  }
  nextTick(() => userRef.value?.focus())
})

function switchLang(lang: string) {
  setLocale(lang as any)
}

function forgotPwd() {
  ElMessage.info(t('login.forgotTip'))
}

async function handleLogin() {
  const usercode = (form.value.usercode || '').trim()
  const password = form.value.password || ''
  if (!usercode || !password) {
    ElMessage.warning(t('login.required'))
    return
  }
  loading.value = true
  try {
    // 第一层哈希：sha256(usercode_password)，明文密码不出浏览器
    // 后端再叠加 salt 算第二层，与 ucsdb.account.pwd 比对
    const hash = await stage1Hash(usercode, password)
    const res: any = await api.post('/auth/login', { usercode, password: hash })
    setToken(res.access_token)
    userStore.setUser({
      display_name: res.display_name,
      usercode: res.usercode,
      accountname: res.accountname,
    })
    if (remember.value) localStorage.setItem('loginUsercode', usercode)
    else localStorage.removeItem('loginUsercode')
    ElMessage.success(t('login.success'))
    // 登录后直接进首页；hash 模式下地址栏固定为 #/page，后续点菜单不再改地址
    router.replace('/page')
  } catch (e) {
    // 拦截器已提示错误
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  --login-primary: #4A9D8F;
  --login-primary-dark: #3B8577;
  --login-ink: #1e293b;
  --login-muted: #64748b;
  min-height: 100vh;
  display: flex;
  align-items: stretch;
  overflow: hidden;
  background: #fff;
}

/* 左侧插画区：品牌 + 渐变背景（登录框整体移入右侧白色面板） */
.login-visual {
  position: relative;
  flex: 1 1 54%;
  min-width: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background:
    radial-gradient(1100px 620px at 12% 8%, rgba(122, 193, 178, 0.28) 0%, rgba(122, 193, 178, 0) 62%),
    radial-gradient(900px 520px at 70% 90%, rgba(160, 214, 202, 0.32) 0%, rgba(160, 214, 202, 0) 60%),
    linear-gradient(135deg, #f5fbfa 0%, #eaf6f3 52%, #fbfdfc 100%);
}
.login-visual::after {
  content: '';
  position: absolute;
  bottom: -32%;
  left: -12%;
  width: 92%;
  height: 62%;
  background: linear-gradient(158deg, transparent 45%, rgba(150, 205, 192, 0.28) 100%);
  transform: skewY(-7deg);
  pointer-events: none;
}

/* 顶部：仅左侧品牌区 */
.login-header {
  position: relative;
  z-index: 2;
  height: 84px;
  flex-shrink: 0;
  padding: 0 clamp(24px, 5vw, 80px);
  display: flex;
  align-items: center;
}
.brand { display: flex; align-items: center; gap: 12px; }
.brand-mark { display: flex; align-items: center; justify-content: center; width: 44px; height: 44px; }
.brand-text { display: flex; flex-direction: column; line-height: 1.2; }
.brand-text strong { font-size: 18px; color: #1d4a44; font-weight: 700; letter-spacing: 0.3px; }
.brand-text small { margin-top: 3px; font-size: 11px; color: #7c8aa3; letter-spacing: 0.2px; }

/* 左侧插画居中 */
.illustration-wrap {
  position: relative;
  z-index: 2;
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 clamp(16px, 3vw, 48px) 32px;
}

/* 右侧：整块白色背景，登录框整体嵌入其中 */
.login-panel {
  position: relative;
  flex: 0 0 46%;
  min-width: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px clamp(24px, 4vw, 72px);
  background: #ffffff;
  box-shadow: -18px 0 48px rgba(45, 110, 99, 0.05);
}

/* 登录卡片 */
.login-card {
  width: 100%;
  max-width: 400px;
  background: #ffffff;
  border: 0;
  border-radius: 16px;
  padding: 8px 0;
  box-shadow: none;
}
.card-title {
  margin: 0;
  text-align: center;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: 1px;
  background: linear-gradient(135deg, #1d4a44 0%, var(--login-primary) 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.card-title-line {
  display: block;
  width: 28px;
  height: 3px;
  margin: 12px auto 30px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--login-primary) 0%, #8fd0c3 100%);
}

.field {
  position: relative;
  display: flex;
  align-items: center;
  height: 48px;
  margin-bottom: 18px;
  padding: 0 14px;
  border: 1px solid #e4ebf5;
  border-radius: 8px;
  background: #f7f9fd;
  transition: border-color .18s ease, box-shadow .18s ease, background .18s ease;
}
.field:focus-within { border-color: var(--login-primary); background: #fff; box-shadow: 0 0 0 3px rgba(74, 157, 143, .14); }
.field-icon { font-size: 17px; color: #9aa8bd; margin-right: 10px; flex-shrink: 0; }
.field-input {
  flex: 1;
  min-width: 0;
  height: 100%;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 14px;
  color: var(--login-ink);
}
.field-input::placeholder { color: #aab6c8; }
.field-eye { font-size: 17px; color: #9aa8bd; cursor: pointer; flex-shrink: 0; }
.field-eye:hover { color: var(--login-primary); }

.form-extras { display: flex; align-items: center; justify-content: space-between; margin: 2px 0 24px; }
.form-extras :deep(.el-checkbox) { height: auto; }
.form-extras :deep(.el-checkbox__label) { font-size: 13px; color: var(--login-muted); padding-left: 6px; }
.forgot-link { font-size: 13px; color: var(--login-primary); text-decoration: none; }
.forgot-link:hover { text-decoration: underline; }

.login-button {
  width: 100%;
  height: 46px;
  border: 0;
  border-radius: 8px;
  background: linear-gradient(135deg, #5cb4a6 0%, var(--login-primary-dark) 100%);
  color: #fff;
  font-size: 16px;
  font-weight: 500;
  letter-spacing: 2px;
  cursor: pointer;
  transition: filter .18s ease, box-shadow .18s ease, transform .18s ease;
  box-shadow: 0 8px 20px rgba(74, 157, 143, .28);
}
.login-button:hover:not(:disabled) { filter: brightness(1.06); box-shadow: 0 10px 24px rgba(74, 157, 143, .38); transform: translateY(-1px); }
.login-button:disabled { opacity: .7; cursor: not-allowed; }

/* 登录框下方语言切换 */
.lang-switch {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid #eef1f6;
}
.lang-item {
  padding: 6px 13px;
  border: 0;
  border-radius: 15px;
  background: transparent;
  color: #8a97ab;
  font-size: 12px;
  cursor: pointer;
  transition: color .18s ease, background .18s ease;
}
.lang-item:hover { color: var(--login-primary); background: #eef7f4; }
.lang-item.active { color: #fff; background: linear-gradient(135deg, #5cb4a6 0%, var(--login-primary-dark) 100%); }

/* 响应式 */
@media (max-width: 1100px) {
  .login-visual { flex-basis: 46%; }
  .login-panel { flex-basis: 54%; min-width: 360px; }
  .login-card { max-width: 360px; }
}
@media (max-width: 860px) {
  .login-page { justify-content: center; background: linear-gradient(135deg, #f5fbfa 0%, #eaf6f3 100%); }
  .login-visual { display: none; }
  .login-panel { flex: 1 1 auto; min-width: 0; max-width: 460px; padding: 32px 28px; background: #fff; box-shadow: 0 12px 40px rgba(45, 110, 99, 0.10); border-radius: 16px; margin: 24px; }
  .login-card { max-width: 100%; padding: 0; }
}
</style>
