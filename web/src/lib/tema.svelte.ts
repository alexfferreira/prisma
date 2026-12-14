/** Tema claro/escuro e cor de destaque, guardados neste navegador. */
export const CORES = ['#4f46e5', '#2563eb', '#0f766e', '#c2410c'];

function lerTema(): 'claro' | 'escuro' {
	return document.documentElement.dataset.tema === 'escuro' ? 'escuro' : 'claro';
}

export const aparencia = $state({
	tema: typeof document === 'undefined' ? ('claro' as const) : lerTema(),
	destaque: (typeof localStorage !== 'undefined' && localStorage.getItem('prisma.destaque')) || CORES[0]
});

export function alternarTema(): void {
	aparencia.tema = aparencia.tema === 'escuro' ? 'claro' : 'escuro';
	document.documentElement.dataset.tema = aparencia.tema;
	localStorage.setItem('prisma.tema', aparencia.tema);
}

export function definirDestaque(cor: string): void {
	aparencia.destaque = cor;
	document.documentElement.style.setProperty('--accent', cor);
	localStorage.setItem('prisma.destaque', cor);
}
