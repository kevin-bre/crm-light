import { ref } from 'vue'

// The message currently shown in the corner, or null.
export const toast = ref(null)
// Timer that hides the message again; a new message restarts it.
let timer

export function notify(text, kind = 'success') {
  toast.value = { text, kind }
  clearTimeout(timer)
  timer = setTimeout(() => {
    toast.value = null
  }, 3500)
}

// Runs an action, shows a success or error message and reports whether it worked.
export async function attempt(action, successText) {
  try {
    await action()
    if (successText) notify(successText)
    return true
  } catch (err) {
    notify(err.message, 'error')
    return false
  }
}
