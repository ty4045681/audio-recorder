import adapter from '@sveltejs/adapter-static';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

const vitePreprocessor = vitePreprocess();

/** @type {import('@sveltejs/kit').Config} */
const config = {
  preprocess: {
    style: async (opts) => {
      // layerchart v2 ships @layer styles that fail isolated Tailwind PostCSS preprocessing
      if (opts.filename?.includes('node_modules/layerchart')) {
        return { code: opts.content };
      }
      return vitePreprocessor.style(opts);
    }
  },
  kit: {
    adapter: adapter({
      fallback: 'index.html'
    })
  }
};

export default config;
