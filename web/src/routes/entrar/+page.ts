import { api, type ConfigPublica } from '#lib';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	const config = await api<ConfigPublica>('/config', { fetch }).catch(() => ({ nome: 'Prisma', senha_tamanho_minimo: 8 }));
	return { config };
};
