<script lang="ts">
	import { alternarTema } from './tema.svelte';
</script>

<button type="button" class="btn icone" onclick={alternarTema} aria-label="Alternar tema claro e escuro">
	<svg aria-hidden="true" width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6">
		<circle cx="10" cy="10" r="7"></circle>
		<path d="M10 3a7 7 0 0 0 0 14z" fill="currentColor"></path>
	</svg>
</button>
