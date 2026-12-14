import { api, type Grupo, type Usuario } from '#lib';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => {
	const [usuarios, grupos] = await Promise.all([api<Usuario[]>('/usuarios', { fetch }), api<Grupo[]>('/grupos', { fetch })]);
	return { usuarios, grupos };
};
