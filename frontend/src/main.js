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
    { path: '/', component: PipelineView, meta: { title: 'Pipeline' } },
    { path: '/customers', component: CustomersView, meta: { title: 'Kunden' } },
    { path: '/customers/:id', component: CustomerDetailView, props: true, meta: { title: 'Kunde' } },
    { path: '/opportunities', component: OpportunitiesView, meta: { title: 'Opportunities' } },
    // Unknown addresses lead back to the start page instead of an empty page.
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

// The browser tab shows the current page; the customer page refines it with the name.
router.afterEach((to) => {
  document.title = `${to.meta.title} – CRM Light`
})

createApp(App).use(router).mount('#app')
