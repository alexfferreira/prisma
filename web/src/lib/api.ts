/** Erro devolvido pela API, no formato único { erro: { codigo, mensagem, detalhe } }. */
export class ErroApi extends Error {
	constructor(
		public status: number,
		public codigo: string,
		mensagem: string,
		public detalhe: unknown = null
	) {
		super(mensagem);
	}
}

type Opcoes = { metodo?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'; corpo?: unknown; fetch?: typeof fetch };

export async function api<T = void>(caminho: string, opcoes: Opcoes = {}): Promise<T> {
	const buscar = opcoes.fetch ?? fetch;
	let resposta: Response;
	try {
		resposta = await buscar(`/api${caminho}`, {
			method: opcoes.metodo ?? 'GET',
			credentials: 'same-origin',
			headers: opcoes.corpo === undefined ? undefined : { 'content-type': 'application/json' },
			body: opcoes.corpo === undefined ? undefined : JSON.stringify(opcoes.corpo)
		});
	} catch {
		throw new ErroApi(0, 'sem_conexao', 'Não foi possível falar com o servidor. Tente de novo.');
	}
	if (resposta.status === 204) return undefined as T;
	const dados = await resposta.json().catch(() => null);
	if (!resposta.ok) {
		const erro = dados?.erro;
		throw new ErroApi(resposta.status, erro?.codigo ?? 'erro', erro?.mensagem ?? 'Algo deu errado. Tente de novo.', erro?.detalhe);
	}
	return dados as T;
}

export function mensagemDe(erro: unknown): string {
	return erro instanceof ErroApi ? erro.message : 'Algo deu errado. Tente de novo.';
}
