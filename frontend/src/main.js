import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import PipelineView from './views/PipelineView.vue'
import CustomersView from './views/CustomersView.vue'
import CustomerDetailView from './views/CustomerDetailView.vue'
import OpportunitiesView from './views/OpportunitiesView.vue'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: PipelineView },
    { path: '/customers', component: CustomersView },
    { path: '/customers/:id', component: CustomerDetailView, props: true },
    { path: '/opportunities', component: OpportunitiesView },
  ],
})

createApp(App).use(router).mount('#app')
