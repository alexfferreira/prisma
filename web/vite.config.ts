import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

// O frontend é uma aplicação de página única: o build gera arquivos estáticos,
// servidos pelo nginx, que também encaminha /api para a API.
export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			adapter: adapter({ fallback: '200.html' })
		})
	],
	server: {
		// Em desenvolvimento, /api vai para a API rodando localmente.
		proxy: { '/api': process.env.PRISMA_API_URL ?? 'http://localhost:8000' }
	}
});
