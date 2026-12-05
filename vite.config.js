import {defineConfig} from 'vite';
export default defineConfig({base:process.env.SITE_BASE||'/cube-model-demos/',build:{outDir:'docs'},worker:{format:'es'}});
