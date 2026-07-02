import tailwindcss from 'tailwindcss';
import autoprefixer from 'autoprefixer';

/** layerchart component styles use @layer without a local @tailwind base; skip in production build */
function skipLayerchart() {
  return {
    postcssPlugin: 'skip-layerchart-tailwind',
    Once(root, { result }) {
      if (result.opts.from?.includes('layerchart')) {
        root.removeAll();
      }
    }
  };
}
skipLayerchart.postcss = true;

export default {
  plugins: [skipLayerchart(), tailwindcss(), autoprefixer()]
};
