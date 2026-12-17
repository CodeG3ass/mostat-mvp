import {defineConfig} from 'vite';
export default defineConfig({resolve:{alias:{vue:'vue/dist/vue.esm-bundler.js'}},build:{outDir:'../static',emptyOutDir:true},server:{proxy:{'/api':'http://127.0.0.1:8000','/health':'http://127.0.0.1:8000'}}});
