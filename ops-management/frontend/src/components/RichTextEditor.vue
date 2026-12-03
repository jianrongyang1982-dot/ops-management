<template>
  <div class="rich-editor">
    <div class="rt-toolbar">
      <div class="rt-group">
        <button type="button" title="加粗" @mousedown.prevent="exec('bold')"><b>B</b></button>
        <button type="button" title="斜体" @mousedown.prevent="exec('italic')"><i>I</i></button>
        <button type="button" title="下划线" @mousedown.prevent="exec('underline')"><u>U</u></button>
        <button type="button" title="删除线" @mousedown.prevent="exec('strikeThrough')"><s>S</s></button>
      </div>
      <div class="rt-group">
        <el-select v-model="fontSize" size="small" class="rt-select" @change="applyFontSize">
          <el-option label="正文" value="3" />
          <el-option label="小标题" value="4" />
          <el-option label="标题" value="5" />
          <el-option label="大标题" value="6" />
        </el-select>
        <el-select v-model="fontFamily" size="small" class="rt-select-font" @change="applyFontFamily">
          <el-option label="默认字体" value="" />
          <el-option label="宋体" value="SimSun" />
          <el-option label="微软雅黑" value="Microsoft YaHei" />
          <el-option label="黑体" value="SimHei" />
          <el-option label="Arial" value="Arial" />
        </el-select>
      </div>
      <div class="rt-group">
        <button type="button" title="文字颜色" @mousedown.prevent="colorPanel = colorPanel === 'fg' ? '' : 'fg'">
          <span class="rt-color-btn" style="color:#f56c6c">A<span class="rt-color-bar" style="background:#f56c6c"></span></span>
        </button>
        <button type="button" title="背景颜色" @mousedown.prevent="colorPanel = colorPanel === 'bg' ? '' : 'bg'">
          <span class="rt-color-btn">A<span class="rt-color-bar" style="background:#f7ba2a"></span></span>
        </button>
        <div v-if="colorPanel" class="rt-color-panel">
          <span v-for="c in colors" :key="c" class="rt-color-cell" :style="{ background: c }"
            @mousedown.prevent="applyColor(c)" />
        </div>
      </div>
      <div class="rt-group">
        <button type="button" title="左对齐" @mousedown.prevent="exec('justifyLeft')">≡</button>
        <button type="button" title="居中" @mousedown.prevent="exec('justifyCenter')">☰</button>
        <button type="button" title="右对齐" @mousedown.prevent="exec('justifyRight')">≡</button>
      </div>
      <div class="rt-group">
        <button type="button" title="无序列表" @mousedown.prevent="exec('insertUnorderedList')">•≡</button>
        <button type="button" title="有序列表" @mousedown.prevent="exec('insertOrderedList')">1≡</button>
      </div>
      <div class="rt-group">
        <button type="button" title="插入链接" @mousedown.prevent="insertLink">🔗</button>
        <button type="button" title="插入图片" @mousedown.prevent="triggerImage">🖼</button>
        <button type="button" title="表情" @mousedown.prevent="emojiPanel = !emojiPanel">☺</button>
        <div v-if="emojiPanel" class="rt-emoji-panel">
          <span v-for="e in emojis" :key="e" @mousedown.prevent="insertText(e)">{{ e }}</span>
        </div>
      </div>
      <div class="rt-group">
        <button type="button" title="撤销" @mousedown.prevent="exec('undo')">↶</button>
        <button type="button" title="重做" @mousedown.prevent="exec('redo')">↷</button>
        <button type="button" title="清除格式" @mousedown.prevent="exec('removeFormat')">⌫</button>
      </div>
      <input ref="imageInput" type="file" accept="image/*" style="display:none" @change="onImageChange" />
    </div>
    <div
      ref="editorRef"
      class="rt-content"
      contenteditable="true"
      :data-placeholder="placeholder"
      @input="onInput"
      @blur="onInput"
    ></div>
    <div class="rt-footer">
      <span>字数 {{ charCount }} / {{ maxLength }}</span>
      <span>图片、视频（上传图片、图标上传、优惠券链接等）</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { ElMessageBox } from 'element-plus'

const props = withDefaults(defineProps<{
  modelValue?: string
  placeholder?: string
  maxLength?: number
}>(), {
  modelValue: '',
  placeholder: '请输入通知内容...',
  maxLength: 20000,
})

const emit = defineEmits<{ (e: 'update:modelValue', value: string): void }>()

const editorRef = ref<HTMLElement | null>(null)
const imageInput = ref<HTMLInputElement | null>(null)
const innerHtml = ref(props.modelValue || '')
const fontSize = ref('3')
const fontFamily = ref('')
const colorPanel = ref('')
const emojiPanel = ref(false)
const colors = ['#000000', '#f56c6c', '#e6a23c', '#67c23a', '#409eff', '#909399', '#722ed1', '#ffffff', '#f7ba2a']
const emojis = ['😀', '😊', '😂', '😍', '👍', '👏', '🎉', '❤️', '⭐', '🔥', '📢', '✅', '⚠️', '💡', '📌', '🙏']

const charCount = computed(() => {
  const el = editorRef.value
  if (!el) return 0
  return (el.innerText || '').replace(/\s/g, '').length
})

watch(() => props.modelValue, (v) => {
  const current = editorRef.value?.innerHTML || ''
  // 仅在外部值与当前内容不同时重置（如编辑加载），避免输入时光标跳动
  if (v !== current) {
    innerHtml.value = v || ''
    nextTick(() => { if (editorRef.value) editorRef.value.innerHTML = v || '' })
  }
})

onMounted(() => {
  if (editorRef.value) editorRef.value.innerHTML = props.modelValue || ''
})

function focus() { editorRef.value?.focus() }

function onInput() {
  const html = editorRef.value?.innerHTML || ''
  innerHtml.value = html
  emit('update:modelValue', html)
}

function exec(command: string, value: string | null = null) {
  focus()
  document.execCommand(command, false, value || undefined)
  onInput()
}

function applyFontSize() { exec('fontSize', fontSize.value) }
function applyFontFamily() { exec('fontName', fontFamily.value) }

function applyColor(c: string) {
  if (colorPanel.value === 'fg') exec('foreColor', c)
  else exec('hiliteColor', c)
  colorPanel.value = ''
}

function insertText(text: string) {
  exec('insertText', text)
  emojiPanel.value = false
}

async function insertLink() {
  try {
    const url = await ElMessageBox.prompt('请输入链接地址', '插入链接', { inputPlaceholder: 'https://' })
    if (url.value) exec('createLink', url.value)
  } catch { /* 取消 */ }
}

function triggerImage() { imageInput.value?.click() }

function onImageChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (file.size > 2 * 1024 * 1024) {
    ElMessageBox.alert('图片不能超过 2MB', '提示')
    input.value = ''
    return
  }
  const reader = new FileReader()
  reader.onload = () => {
    if (typeof reader.result === 'string') exec('insertImage', reader.result)
  }
  reader.readAsDataURL(file)
  input.value = ''
}
</script>

<style scoped>
.rich-editor { border: 1px solid #dcdfe6; border-radius: 4px; overflow: hidden; }
.rt-toolbar { display: flex; flex-wrap: wrap; gap: 4px; padding: 6px 8px; background: #fafafa; border-bottom: 1px solid #ebeef5; position: relative; }
.rt-group { display: flex; align-items: center; gap: 2px; padding-right: 6px; border-right: 1px solid #e4e7ed; position: relative; }
.rt-group:last-child { border-right: none; }
.rt-toolbar button { min-width: 26px; height: 26px; border: 1px solid transparent; background: transparent; border-radius: 3px; cursor: pointer; color: #606266; font-size: 13px; padding: 0 4px; }
.rt-toolbar button:hover { background: #e9e9eb; border-color: #dcdfe6; }
.rt-select { width: 88px; }
.rt-select-font { width: 110px; }
.rt-color-btn { position: relative; font-weight: 700; }
.rt-color-bar { position: absolute; left: 0; right: 0; bottom: -3px; height: 3px; }
.rt-color-panel, .rt-emoji-panel { position: absolute; top: 32px; left: 0; z-index: 20; background: #fff; border: 1px solid #dcdfe6; border-radius: 4px; padding: 8px; box-shadow: 0 2px 12px rgba(0,0,0,.1); display: flex; flex-wrap: wrap; gap: 4px; width: 220px; }
.rt-color-cell { width: 20px; height: 20px; border-radius: 3px; cursor: pointer; border: 1px solid #dcdfe6; }
.rt-emoji-panel span { font-size: 18px; cursor: pointer; padding: 2px; }
.rt-content { min-height: 300px; padding: 12px 16px; outline: none; font-size: 14px; line-height: 1.7; color: #303133; overflow-y: auto; }
.rt-content:empty::before { content: attr(data-placeholder); color: #a8abb2; }
.rt-footer { display: flex; justify-content: space-between; padding: 6px 12px; font-size: 11px; color: #909399; border-top: 1px solid #ebeef5; background: #fafafa; }
</style>
