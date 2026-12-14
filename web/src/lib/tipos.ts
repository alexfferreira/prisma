export type Perfil = 'admin' | 'usuario';

export type Atributos = { pa: string[]; area: string | null };

export type GrupoResumo = { id: number; nome: string };

export type Usuario = {
	id: number;
	nome: string;
	email: string;
	perfil: Perfil;
	ativo: boolean;
	atributos: Atributos;
	deve_trocar_senha: boolean;
	grupos: GrupoResumo[];
};

export type Eu = Usuario & { acesso_total: boolean };

export type Grupo = { id: number; nome: string; acesso_total: boolean; membros: number[] };

export type ConfigPublica = { nome: string; senha_tamanho_minimo: number };
