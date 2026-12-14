<script lang="ts">
	import type { Snippet } from 'svelte';

	let { aberto = $bindable(false), titulo, children }: { aberto: boolean; titulo: string; children: Snippet } = $props();
	let el: HTMLDialogElement | undefined = $state();

	$effect(() => {
		if (!el) return;
		if (aberto && !el.open) el.showModal();
		if (!aberto && el.open) el.close();
	});
</script>

<dialog bind:this={el} onclose={() => (aberto = false)} aria-label={titulo}>
	<header>
		<h2>{titulo}</h2>
		<button type="button" class="btn icone" onclick={() => (aberto = false)} aria-label="Fechar">
			<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M3 3l10 10M13 3L3 13"></path></svg>
		</button>
	</header>
	{#if aberto}
		{@render children()}
	{/if}
</dialog>

<style>
	dialog {
		width: min(560px, calc(100vw - 32px));
		padding: 24px;
		border: 1px solid var(--line);
		border-radius: 18px;
		background: var(--surface);
		color: var(--text);
		box-shadow: 0 24px 64px rgba(0, 0, 0, 0.25);
	}
	dialog::backdrop { background: rgba(0, 0, 0, 0.45); }
	header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 20px; }
	h2 { font-size: 18px; font-weight: 700; }
</style>
