<script lang="ts">
	let { tamanho = 32 }: { tamanho?: number } = $props();
</script>

<span class="logo" style:--t="{tamanho}px" aria-hidden="true">
	<i style:height="30%"></i><i style:height="70%"></i><i style:height="48%"></i>
</span>

<style>
	.logo {
		width: var(--t);
		height: var(--t);
		padding: calc(var(--t) * 0.25);
		gap: calc(var(--t) * 0.09);
		border-radius: calc(var(--t) * 0.28);
		background: var(--accent);
		display: inline-flex;
		align-items: flex-end;
		justify-content: center;
		flex: none;
	}
	i { width: calc(var(--t) * 0.1); border-radius: 2px; background: #fff; }
</style>
