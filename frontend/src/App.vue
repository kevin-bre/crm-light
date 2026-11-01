<template>
  <header class="topbar">
    <strong class="brand">CRM Light</strong>
    <nav>
      <RouterLink to="/">Pipeline</RouterLink>
      <RouterLink to="/customers">Kunden</RouterLink>
      <RouterLink to="/opportunities">Opportunities</RouterLink>
    </nav>
  </header>
  <main class="page">
    <RouterView />
  </main>
</template>
