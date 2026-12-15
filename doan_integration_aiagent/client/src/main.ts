import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './assets/main.css'
import 'vue-sonner/style.css'
import { initializeInterfaceTheme } from './utils/interfaceTheme'

initializeInterfaceTheme()

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
