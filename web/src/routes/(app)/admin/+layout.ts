import { redirect } from '@sveltejs/kit';
import type { LayoutLoad } from './$types';

// A área de administração só existe para o perfil de administrador.
export const load: LayoutLoad = async ({ parent }) => {
	const { eu } = await parent();
	if (eu.perfil !== 'admin') redirect(307, '/');
};
