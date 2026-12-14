<script lang="ts">
	import { api, mensagemDe, type Grupo, type Perfil, type Usuario } from '#lib';
	import Dialogo from '#lib/Dialogo.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	// As listas começam com o que a página carregou e são recarregadas após cada alteração.
	let usuarios = $state<Usuario[]>([]);
	let grupos = $state<Grupo[]>([]);
	$effect.pre(() => {
		usuarios = data.usuarios;
		grupos = data.grupos;
	});

	let aba = $state<'usuarios' | 'grupos'>('usuarios');
	let busca = $state('');
	let erro = $state('');
	let salvando = $state(false);

	const filtrados = $derived(
		usuarios.filter((u) => `${u.nome} ${u.email}`.toLowerCase().includes(busca.trim().toLowerCase()))
	);

	async function recarregar() {
		[usuarios, grupos] = await Promise.all([api<Usuario[]>('/usuarios'), api<Grupo[]>('/grupos')]);
	}

	async function executar(acao: () => Promise<void>) {
		erro = '';
		salvando = true;
		try {
			await acao();
			await recarregar();
		} catch (e) {
			erro = mensagemDe(e);
		} finally {
			salvando = false;
		}
	}

	// ----- Usuário -----
	let dlgUsuario = $state(false);
	let editando = $state<Usuario | null>(null);
	let fUsuario = $state({ nome: '', email: '', perfil: 'usuario' as Perfil, pa: '', area: '', ativo: true, grupos: [] as number[] });

	function novoUsuario() {
		editando = null;
		fUsuario = { nome: '', email: '', perfil: 'usuario', pa: '', area: '', ativo: true, grupos: [] };
		erro = '';
		dlgUsuario = true;
	}

	function editarUsuario(u: Usuario) {
		editando = u;
		fUsuario = {
			nome: u.nome,
			email: u.email,
			perfil: u.perfil,
			pa: (u.atributos.pa ?? []).join(', '),
			area: u.atributos.area ?? '',
			ativo: u.ativo,
			grupos: u.grupos.map((g) => g.id)
		};
		erro = '';
		dlgUsuario = true;
	}

	function salvarUsuario(evento: SubmitEvent) {
		evento.preventDefault();
		const corpo = {
			nome: fUsuario.nome,
			email: fUsuario.email,
			perfil: fUsuario.perfil,
			atributos: { pa: fUsuario.pa.split(',').map((p) => p.trim()).filter(Boolean), area: fUsuario.area.trim() || null },
			grupos: fUsuario.grupos
		};
		executar(async () => {
			if (editando) {
				await api(`/usuarios/${editando.id}`, { metodo: 'PATCH', corpo: { ...corpo, ativo: fUsuario.ativo } });
			} else {
				const criado = await api<Usuario & { senha_provisoria: string }>('/usuarios', { metodo: 'POST', corpo });
				mostrarSenha(criado.nome, criado.senha_provisoria);
			}
			dlgUsuario = false;
		});
	}

	// ----- Senha provisória -----
	let dlgSenha = $state(false);
	let senha = $state({ nome: '', valor: '', copiada: false });

	function mostrarSenha(nome: string, valor: string) {
		senha = { nome, valor, copiada: false };
		dlgSenha = true;
	}

	function redefinirSenha(u: Usuario) {
		executar(async () => {
			const r = await api<{ senha_provisoria: string }>(`/usuarios/${u.id}/senha-provisoria`, { metodo: 'POST' });
			mostrarSenha(u.nome, r.senha_provisoria);
		});
	}

	async function copiarSenha() {
		await navigator.clipboard.writeText(senha.valor);
		senha.copiada = true;
	}

	// ----- Grupo -----
	let dlgGrupo = $state(false);
	let grupoEditado = $state<Grupo | null>(null);
	let fGrupo = $state({ nome: '', acesso_total: false, membros: [] as number[] });
	let dlgExcluir = $state(false);

	function novoGrupo() {
		grupoEditado = null;
		fGrupo = { nome: '', acesso_total: false, membros: [] };
		erro = '';
		dlgGrupo = true;
	}

	function editarGrupo(g: Grupo) {
		grupoEditado = g;
		fGrupo = { nome: g.nome, acesso_total: g.acesso_total, membros: [...g.membros] };
		erro = '';
		dlgGrupo = true;
	}

	function salvarGrupo(evento: SubmitEvent) {
		evento.preventDefault();
		executar(async () => {
			const corpo = { nome: fGrupo.nome, acesso_total: fGrupo.acesso_total };
			const g = grupoEditado
				? await api<Grupo>(`/grupos/${grupoEditado.id}`, { metodo: 'PATCH', corpo })
				: await api<Grupo>('/grupos', { metodo: 'POST', corpo });
			await api(`/grupos/${g.id}/membros`, { metodo: 'PUT', corpo: { usuarios: fGrupo.membros } });
			dlgGrupo = false;
		});
	}

	function excluirGrupo() {
		executar(async () => {
			if (grupoEditado) await api(`/grupos/${grupoEditado.id}`, { metodo: 'DELETE' });
			dlgExcluir = false;
			dlgGrupo = false;
		});
	}
</script>

<svelte:head><title>Usuários e grupos · {data.config.nome}</title></svelte:head>

<header class="cabecalho">
	<div>
		<h1>Usuários e grupos</h1>
		<p class="mudo">Quem entra na ferramenta, a que grupos pertence e que dados pode ver.</p>
	</div>
	{#if aba === 'usuarios'}
		<button type="button" class="btn primario" onclick={novoUsuario}>Novo usuário</button>
	{:else}
		<button type="button" class="btn primario" onclick={novoGrupo}>Novo grupo</button>
	{/if}
</header>

<div class="filtros">
	<div class="abas" role="group" aria-label="Lista exibida">
		<button type="button" class="aba" aria-pressed={aba === 'usuarios'} onclick={() => (aba = 'usuarios')}>Usuários ({usuarios.length})</button>
		<button type="button" class="aba" aria-pressed={aba === 'grupos'} onclick={() => (aba = 'grupos')}>Grupos ({grupos.length})</button>
	</div>
	{#if aba === 'usuarios'}
		<label class="so-leitor" for="busca">Buscar usuário</label>
		<input id="busca" class="entrada busca" type="search" bind:value={busca} placeholder="Buscar por nome ou e-mail" />
	{/if}
</div>

{#if erro && !dlgUsuario && !dlgGrupo}<p class="erro" role="alert">{erro}</p>{/if}

{#if aba === 'usuarios'}
	<div class="cartao rolagem">
		<table class="dados" style:min-width="860px">
			<thead>
				<tr><th>Nome</th><th>E-mail</th><th>Grupos</th><th>PA</th><th>Perfil</th><th>Situação</th><th class="acoes">Ações</th></tr>
			</thead>
			<tbody>
				{#each filtrados as u (u.id)}
					<tr>
						<th scope="row">{u.nome}</th>
						<td class="mudo">{u.email}</td>
						<td class="mudo">{u.grupos.map((g) => g.nome).join(', ') || '—'}</td>
						<td>{u.atributos.pa?.join(', ') || '—'}</td>
						<td class="mudo">{u.perfil === 'admin' ? 'Administrador' : 'Usuário'}</td>
						<td>
							{#if !u.ativo}<span class="chip">Inativo</span>
							{:else if u.deve_trocar_senha}<span class="chip">Senha provisória</span>
							{:else}<span class="chip destaque">Ativo</span>{/if}
						</td>
						<td class="acoes">
							<button type="button" class="btn" onclick={() => editarUsuario(u)} aria-label="Editar {u.nome}">Editar</button>
							<button type="button" class="btn" onclick={() => redefinirSenha(u)} disabled={salvando} aria-label="Redefinir a senha de {u.nome}">Redefinir senha</button>
						</td>
					</tr>
				{:else}
					<tr><td colspan="7" class="mudo">Nenhum usuário encontrado.</td></tr>
				{/each}
			</tbody>
		</table>
	</div>
	<p class="aviso">O PA e a área de cada pessoa alimentam as regras de acesso por linha. Quem não tem PA preenchido não vê linhas das fontes com regra.</p>
{:else}
	<div class="cartao rolagem">
		<table class="dados" style:min-width="560px">
			<thead>
				<tr><th>Grupo</th><th>Pessoas</th><th>Acesso aos dados</th><th class="acoes">Ações</th></tr>
			</thead>
			<tbody>
				{#each grupos as g (g.id)}
					<tr>
						<th scope="row">{g.nome}</th>
						<td>{g.membros.length}</td>
						<td>
							{#if g.acesso_total}<span class="chip destaque">Acesso total</span>{:else}<span class="chip">Segue as regras de linha</span>{/if}
						</td>
						<td class="acoes"><button type="button" class="btn" onclick={() => editarGrupo(g)} aria-label="Editar o grupo {g.nome}">Editar</button></td>
					</tr>
				{:else}
					<tr><td colspan="4" class="mudo">Nenhum grupo cadastrado.</td></tr>
				{/each}
			</tbody>
		</table>
	</div>
	<p class="aviso">Quem pertence a um grupo com acesso total vê todas as linhas de todas as fontes de dados. Administradores também.</p>
{/if}

<Dialogo bind:aberto={dlgUsuario} titulo={editando ? 'Editar usuário' : 'Novo usuário'}>
	<form class="formulario" onsubmit={salvarUsuario}>
		{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
		<label class="campo"><span>Nome</span><input bind:value={fUsuario.nome} required minlength="2" /></label>
		<label class="campo"><span>E-mail</span><input type="email" bind:value={fUsuario.email} required /></label>
		<div class="dupla">
			<label class="campo"><span>Perfil</span>
				<select bind:value={fUsuario.perfil}><option value="usuario">Usuário</option><option value="admin">Administrador</option></select>
			</label>
			<label class="campo"><span>Área</span><input bind:value={fUsuario.area} placeholder="Ex.: Crédito" /></label>
		</div>
		<label class="campo"><span>PA</span>
			<input bind:value={fUsuario.pa} placeholder="Ex.: 003 ou 001, 003" />
			<small class="ajuda">Para mais de um PA, separe por vírgula.</small>
		</label>
		{#if grupos.length}
			<fieldset>
				<legend class="rotulo">Grupos</legend>
				{#each grupos as g (g.id)}
					<label class="opcao"><input type="checkbox" bind:group={fUsuario.grupos} value={g.id} />{g.nome}</label>
				{/each}
			</fieldset>
		{/if}
		{#if editando}
			<label class="opcao"><input type="checkbox" bind:checked={fUsuario.ativo} />Usuário ativo</label>
		{:else}
			<p class="ajuda">Ao salvar, o sistema gera uma senha provisória. O usuário troca no primeiro acesso.</p>
		{/if}
		<div class="botoes">
			<button type="button" class="btn" onclick={() => (dlgUsuario = false)}>Cancelar</button>
			<button class="btn primario" disabled={salvando}>{salvando ? 'Salvando…' : 'Salvar'}</button>
		</div>
	</form>
</Dialogo>

<Dialogo bind:aberto={dlgSenha} titulo="Senha provisória">
	<div class="formulario">
		<p>Entregue esta senha a <b>{senha.nome}</b>. Ela aparece só agora e precisa ser trocada no primeiro acesso.</p>
		<p class="senha"><code>{senha.valor}</code></p>
		<div class="botoes">
			<button type="button" class="btn" onclick={copiarSenha}>{senha.copiada ? 'Copiada' : 'Copiar'}</button>
			<button type="button" class="btn primario" onclick={() => (dlgSenha = false)}>Concluir</button>
		</div>
	</div>
</Dialogo>

<Dialogo bind:aberto={dlgGrupo} titulo={grupoEditado ? 'Editar grupo' : 'Novo grupo'}>
	<form class="formulario" onsubmit={salvarGrupo}>
		{#if erro}<p class="erro" role="alert">{erro}</p>{/if}
		<label class="campo"><span>Nome do grupo</span><input bind:value={fGrupo.nome} required minlength="2" /></label>
		<label class="opcao"><input type="checkbox" bind:checked={fGrupo.acesso_total} />Acesso total aos dados</label>
		{#if fGrupo.acesso_total}
			<p class="aviso">As pessoas deste grupo vão ver todas as linhas de todas as fontes, sem regra de PA. A alteração fica registrada na auditoria.</p>
		{/if}
		<fieldset>
			<legend class="rotulo">Pessoas do grupo</legend>
			{#each usuarios as u (u.id)}
				<label class="opcao"><input type="checkbox" bind:group={fGrupo.membros} value={u.id} />{u.nome} <span class="mudo">{u.email}</span></label>
			{/each}
		</fieldset>
		<div class="botoes">
			{#if grupoEditado}
				<button type="button" class="btn perigo esquerda" onclick={() => (dlgExcluir = true)}>Excluir grupo</button>
			{/if}
			<button type="button" class="btn" onclick={() => (dlgGrupo = false)}>Cancelar</button>
			<button class="btn primario" disabled={salvando}>{salvando ? 'Salvando…' : 'Salvar'}</button>
		</div>
	</form>
</Dialogo>

<Dialogo bind:aberto={dlgExcluir} titulo="Excluir grupo">
	<div class="formulario">
		<p>Excluir o grupo <b>{grupoEditado?.nome}</b>? As pessoas continuam cadastradas, mas deixam de pertencer a ele.</p>
		<div class="botoes">
			<button type="button" class="btn" onclick={() => (dlgExcluir = false)}>Cancelar</button>
			<button type="button" class="btn perigo" onclick={excluirGrupo} disabled={salvando}>Excluir</button>
		</div>
	</div>
</Dialogo>

<style>
	.cabecalho { display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-start; justify-content: space-between; }
	h1 { font-size: 26px; font-weight: 700; letter-spacing: -0.01em; margin-bottom: 6px; }
	.cabecalho p { font-size: 15px; }
	.filtros { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }
	.abas { display: flex; gap: 8px; }
	.aba { min-height: 44px; padding: 0 14px; border-radius: 999px; border: 1px solid var(--line); background: var(--surface); color: var(--text); font: inherit; cursor: pointer; }
	.aba[aria-pressed='true'] { border-color: var(--text); background: var(--text); color: var(--surface); font-weight: 600; }
	.busca { flex: 1 1 240px; }
	.acoes .btn { height: 36px; padding: 0 12px; }
	.formulario { display: flex; flex-direction: column; gap: 16px; }
	.dupla { display: flex; flex-wrap: wrap; gap: 16px; }
	.dupla > * { flex: 1 1 180px; }
	fieldset { margin: 0; padding: 0; border: 0; display: flex; flex-direction: column; gap: 2px; max-height: 220px; overflow-y: auto; }
	legend { padding: 0 0 6px; }
	.opcao { min-height: 40px; display: flex; align-items: center; gap: 10px; cursor: pointer; }
	.opcao input { width: 18px; height: 18px; accent-color: var(--accent); flex: none; }
	.botoes { display: flex; flex-wrap: wrap; gap: 12px; justify-content: flex-end; margin-top: 4px; }
	.esquerda { margin-right: auto; }
	.senha { padding: 16px; border-radius: 10px; background: var(--soft); text-align: center; }
	.senha code { font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 20px; letter-spacing: 0.05em; }
</style>
