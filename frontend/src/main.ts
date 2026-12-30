import { createApp } from 'vue';
import './style.css';
import App from './App.vue';

// Register lightweight network-only PWA Service Worker
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js').catch(() => {});
}

createApp(App).mount('#app');
