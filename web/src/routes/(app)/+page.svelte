<script lang="ts">
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const primeiroNome = $derived(data.eu.nome.split(/\s+/)[0]);
</script>

<svelte:head><title>Início · {data.config.nome}</title></svelte:head>

<header>
	<h1>Olá, {primeiroNome}</h1>
	<p class="mudo">Seus relatórios e dashboards vão aparecer aqui.</p>
</header>

<section class="cartao vazio">
	<h2>Ainda não há relatórios</h2>
	<p class="mudo">A importação de arquivos e o criador de relatórios entram nas próximas etapas da ferramenta.</p>
	{#if data.eu.perfil === 'admin'}
		<a class="btn primario" href="/admin/usuarios">Cadastrar usuários e grupos</a>
	{/if}
</section>

<style>
	h1 { font-size: 26px; font-weight: 700; letter-spacing: -0.01em; margin-bottom: 6px; }
	header p { font-size: 15px; }
	.vazio { padding: 48px 24px; display: flex; flex-direction: column; align-items: center; gap: 12px; text-align: center; }
	h2 { font-size: 16px; font-weight: 600; }
	.vazio .btn { margin-top: 8px; }
</style>
