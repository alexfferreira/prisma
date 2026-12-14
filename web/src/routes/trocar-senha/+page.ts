import { redirect } from '@sveltejs/kit';
import { api, ErroApi, type ConfigPublica, type Eu } from '#lib';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	try {
		const [eu, config] = await Promise.all([api<Eu>('/eu', { fetch }), api<ConfigPublica>('/config', { fetch })]);
		return { eu, config };
	} catch (e) {
		if (e instanceof ErroApi && e.status === 401) redirect(307, '/entrar');
		throw e;
	}
};
