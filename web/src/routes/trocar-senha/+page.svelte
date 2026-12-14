<script lang="ts">
	import { goto } from '$app/navigation';
	import { api, mensagemDe } from '#lib';
	import Logo from '#lib/Logo.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let atual = $state('');
	let nova = $state('');
	let repetida = $state('');
	let erro = $state('');
	let enviando = $state(false);

	async function salvar(evento: SubmitEvent) {
		evento.preventDefault();
		erro = '';
		if (nova !== repetida) {
			erro = 'As duas senhas novas não são iguais.';
			return;
		}
		enviando = true;
		try {
			await api('/eu/senha', { metodo: 'POST', corpo: { senha_atual: atual, nova_senha: nova } });
			await goto('/');
		} catch (e) {
			erro = mensagemDe(e);
		} finally {
			enviando = false;
		}
	}
</script>

<svelte:head><title>Nova senha · {data.config.nome}</title></svelte:head>

<main>
	<form class="cartao" onsubmit={salvar}>
		<div class="nome"><Logo /><span>{data.config.nome}</span></div>
		<div>
			<h1>Defina a sua senha</h1>
			<p class="mudo">
				{data.eu.deve_trocar_senha ? 'Você entrou com uma senha provisória. Escolha uma senha só sua para continuar.' : 'Escolha uma nova senha.'}
			</p>
		</div>
		{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
		<label class="campo"><span>Senha atual</span>
			<input type="password" bind:value={atual} autocomplete="current-password" required />
		</label>
		<label class="campo"><span>Nova senha</span>
			<input type="password" bind:value={nova} autocomplete="new-password" minlength={data.config.senha_tamanho_minimo} required />
		</label>
		<label class="campo"><span>Repita a nova senha</span>
			<input type="password" bind:value={repetida} autocomplete="new-password" required />
		</label>
		<p class="ajuda">Mínimo de {data.config.senha_tamanho_minimo} caracteres.</p>
		<button class="btn primario" disabled={enviando}>{enviando ? 'Salvando…' : 'Salvar e continuar'}</button>
	</form>
</main>

<style>
	main { min-height: 100vh; padding: 32px 16px; display: flex; align-items: center; justify-content: center; }
	form { width: 100%; max-width: 420px; padding: 32px; display: flex; flex-direction: column; gap: 20px; }
	.nome { display: flex; align-items: center; gap: 10px; font-weight: 600; font-size: 15px; }
	h1 { font-size: 22px; font-weight: 700; margin-bottom: 6px; }
</style>
