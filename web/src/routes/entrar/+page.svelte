<script lang="ts">
	import { goto } from '$app/navigation';
	import { api, mensagemDe, type Eu } from '#lib';
	import BotaoTema from '#lib/BotaoTema.svelte';
	import Logo from '#lib/Logo.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	let email = $state('');
	let senha = $state('');
	let erro = $state('');
	let enviando = $state(false);

	async function entrar(evento: SubmitEvent) {
		evento.preventDefault();
		erro = '';
		enviando = true;
		try {
			const eu = await api<Eu>('/sessao', { metodo: 'POST', corpo: { email, senha } });
			await goto(eu.deve_trocar_senha ? '/trocar-senha' : '/');
		} catch (e) {
			erro = mensagemDe(e);
		} finally {
			enviando = false;
		}
	}
</script>

<svelte:head><title>Entrar · {data.config.nome}</title></svelte:head>

<div class="tela">
	<section class="marca">
		<div class="nome"><Logo tamanho={36} /><span>{data.config.nome}</span></div>
		<div class="chamada">
			<p class="titulo">Seus dados, do seu jeito.</p>
			<p class="mudo texto">Crie relatórios e dashboards sem depender de planilhas soltas nem de exportações.</p>
			<ul>
				<li>Importe planilhas e una tabelas</li>
				<li>Monte relatórios arrastando campos</li>
				<li>Compartilhe com a sua equipe</li>
			</ul>
		</div>
		<span></span>
	</section>
	<main>
		<div class="topo"><BotaoTema /></div>
		<form onsubmit={entrar}>
			<div>
				<h1>Entrar</h1>
				<p class="mudo">Acesse seus relatórios e dashboards.</p>
			</div>
			{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
			<label class="campo"><span>E-mail</span>
				<input type="email" bind:value={email} placeholder="nome@empresa.com.br" autocomplete="username" required />
			</label>
			<label class="campo"><span>Senha</span>
				<input type="password" bind:value={senha} placeholder="Digite sua senha" autocomplete="current-password" required />
			</label>
			<button class="btn primario" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</button>
			<p class="ajuda">Esqueceu a senha? Peça uma senha provisória à equipe de BI.</p>
		</form>
		<p class="ajuda rodape">Acesso restrito a colaboradores.</p>
	</main>
</div>

<style>
	.tela { min-height: 100vh; display: flex; flex-wrap: wrap; }
	.marca {
		flex: 1 1 480px;
		padding: 48px 56px;
		background: var(--surface);
		border-right: 1px solid var(--line);
		display: flex;
		flex-direction: column;
		justify-content: space-between;
		gap: 40px;
	}
	.nome { display: flex; align-items: center; gap: 12px; font-size: 16px; font-weight: 600; }
	.chamada { display: flex; flex-direction: column; gap: 24px; max-width: 460px; }
	.titulo { font-size: 36px; line-height: 1.15; font-weight: 700; letter-spacing: -0.02em; }
	.texto { font-size: 16px; line-height: 1.6; }
	ul { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 14px; font-size: 15px; }
	li { display: flex; align-items: center; gap: 12px; }
	li::before { content: ''; width: 8px; height: 8px; border-radius: 50%; background: var(--accent); }
	main { flex: 1 1 480px; padding: 32px 56px 40px; display: flex; flex-direction: column; gap: 32px; }
	.topo { display: flex; justify-content: flex-end; }
	form { flex: 1; width: 100%; max-width: 380px; margin: 0 auto; display: flex; flex-direction: column; justify-content: center; gap: 20px; }
	h1 { font-size: 28px; font-weight: 700; letter-spacing: -0.01em; margin-bottom: 8px; }
	form .btn { height: 48px; }
	.rodape { text-align: center; }
	@media (max-width: 640px) {
		.marca, main { padding: 32px 24px; }
	}
</style>
