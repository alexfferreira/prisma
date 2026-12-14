<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { api } from '#lib';
	import BotaoTema from '#lib/BotaoTema.svelte';
	import Logo from '#lib/Logo.svelte';
	import { aparencia, CORES, definirDestaque } from '#lib/tema.svelte.ts';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();

	// Itens sem endereço entram nos próximos marcos e aparecem desativados.
	const menu = [
		{ rotulo: 'Início', href: '/' },
		{ rotulo: 'Relatórios' },
		{ rotulo: 'Dashboards' },
		{ rotulo: 'Fontes de dados' },
		{ rotulo: 'Minhas tabelas' }
	];
	const administracao = [{ rotulo: 'Usuários e grupos', href: '/admin/usuarios' }, { rotulo: 'Relatórios padrão' }];

	const iniciais = $derived(data.eu.nome.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join(''));

	function ativo(href: string): boolean {
		return href === '/' ? page.url.pathname === '/' : page.url.pathname.startsWith(href);
	}

	async function sair() {
		await api('/sessao', { metodo: 'DELETE' });
		await goto('/entrar');
	}
</script>

{#snippet item(i: { rotulo: string; href?: string })}
	{#if i.href}
		<a href={i.href} class:ativo={ativo(i.href)} aria-current={ativo(i.href) ? 'page' : undefined}>{i.rotulo}</a>
	{:else}
		<span class="desativado" aria-disabled="true">{i.rotulo} <span class="chip">em breve</span></span>
	{/if}
{/snippet}

<div class="app">
	<nav aria-label="Principal">
		<div class="nome"><Logo /><span>{data.config.nome}</span></div>
		<div class="grupo">
			{#each menu as i (i.rotulo)}{@render item(i)}{/each}
		</div>
		{#if data.eu.perfil === 'admin'}
			<div class="grupo">
				<span class="titulo-grupo">Administração</span>
				{#each administracao as i (i.rotulo)}{@render item(i)}{/each}
			</div>
		{/if}
		<div class="rodape">
			<div class="cores" role="group" aria-label="Cor de destaque">
				{#each CORES as cor (cor)}
					<button type="button" style:background={cor} aria-label="Usar a cor {cor}" aria-pressed={aparencia.destaque === cor} onclick={() => definirDestaque(cor)}></button>
				{/each}
				<BotaoTema />
			</div>
			<div class="usuario">
				<span class="avatar" aria-hidden="true">{iniciais}</span>
				<span class="quem"><b>{data.eu.nome}</b><small>{data.eu.perfil === 'admin' ? 'Administrador' : 'Usuário'}</small></span>
			</div>
			<div class="acoes">
				<a class="btn" href="/trocar-senha">Trocar senha</a>
				<button type="button" class="btn" onclick={sair}>Sair</button>
			</div>
		</div>
	</nav>
	<main>{@render children()}</main>
</div>

<style>
	.app { min-height: 100vh; display: flex; flex-wrap: wrap; }
	nav {
		flex: 1 0 256px;
		padding: 20px 16px;
		background: var(--surface);
		border-right: 1px solid var(--line);
		display: flex;
		flex-direction: column;
		gap: 24px;
	}
	main { flex: 999 1 560px; min-width: 0; padding: 24px 40px 48px; display: flex; flex-direction: column; gap: 24px; }
	.nome { display: flex; align-items: center; gap: 10px; padding: 0 8px; font-size: 15px; font-weight: 600; }
	.grupo { display: flex; flex-direction: column; gap: 2px; }
	.titulo-grupo { padding: 0 12px 6px; font-size: 12px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--muted); }
	.grupo a, .desativado {
		min-height: 44px;
		padding: 0 12px;
		border-radius: 10px;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
		text-decoration: none;
		color: var(--muted);
		white-space: nowrap;
	}
	.grupo a.ativo { font-weight: 600; background: var(--soft); color: var(--text); }
	.grupo a:hover { color: var(--text); }
	.desativado { opacity: 0.7; }
	.desativado .chip { font-size: 11px; }
	.rodape { margin-top: auto; padding-top: 16px; border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 14px; }
	.cores { display: flex; align-items: center; gap: 8px; padding: 0 4px; }
	.cores > button:not(.btn) { width: 28px; height: 28px; border-radius: 50%; border: 2px solid var(--surface); outline: 1px solid var(--line); cursor: pointer; padding: 0; }
	.cores > button[aria-pressed='true'] { outline: 2px solid var(--text); }
	.cores :global(.btn) { margin-left: auto; }
	.usuario { display: flex; align-items: center; gap: 10px; padding: 0 4px; }
	.avatar { width: 34px; height: 34px; border-radius: 50%; background: var(--soft); display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 13px; flex: none; }
	.quem { display: flex; flex-direction: column; min-width: 0; }
	.quem small { font-size: 12px; color: var(--muted); }
	.acoes { display: flex; gap: 8px; }
	.acoes .btn { flex: 1; padding: 0 8px; }
	@media (max-width: 640px) {
		main { padding: 20px 16px 32px; }
	}
</style>
