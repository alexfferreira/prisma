import { redirect } from '@sveltejs/kit';
import { api, ErroApi, type ConfigPublica, type Eu } from '#lib';
import type { LayoutLoad } from './$types';

// Todas as telas internas exigem sessão. Sem ela, vai para o login.
export const load: LayoutLoad = async ({ fetch }) => {
	let eu: Eu;
	try {
		eu = await api<Eu>('/eu', { fetch });
	} catch (e) {
		if (e instanceof ErroApi && e.status === 401) redirect(307, '/entrar');
		throw e;
	}
	if (eu.deve_trocar_senha) redirect(307, '/trocar-senha');
	const config = await api<ConfigPublica>('/config', { fetch });
	return { eu, config };
};
