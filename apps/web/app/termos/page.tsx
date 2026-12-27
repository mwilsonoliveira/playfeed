import type { Metadata } from "next";
import { LegalPage, LegalSection } from "@/components/legal-page";
import { LegalContact } from "@/components/legal-contact";
import { legalContact } from "@/lib/legal-contact";

export const metadata: Metadata = {
  title: "Termos de Uso — Playfeed",
  description: "Entenda as condições de utilização do Playfeed, a atribuição de notícias, ofertas, links externos e solicitações de remoção.",
};

export default function TermsPage() {
  return <LegalPage title="Termos de Uso" intro="Estes termos descrevem as condições de utilização do Playfeed, um agregador independente de notícias de games e ofertas de jogos. Ao navegar, você poderá consultar as publicações e seguir diretamente para as respectivas fontes." other={{href:"/politica-de-privacidade", label:"Leia também a Política de Privacidade"}}>
    <LegalSection title="1. Sobre o serviço">
      <p>O Playfeed é mantido por {legalContact.operator} e organiza informações de portais e serviços de terceiros. A coleta automatizada consulta feeds e sitemaps públicos, exibindo títulos, datas, fontes, pequenos resumos fornecidos pelos portais e miniaturas vinculadas aos metadados disponibilizados pela fonte, quando disponíveis. Não substituímos as reportagens completas nem somos responsáveis pela produção editorial das fontes.</p>
      <p>O serviço é gratuito para consulta, não exige cadastro e não representa os portais, desenvolvedoras, distribuidoras ou lojas listadas.</p>
    </LegalSection>
    <LegalSection title="2. Conteúdo de terceiros e propriedade intelectual">
      <p>As notícias, imagens, marcas, nomes de jogos e demais materiais de terceiros continuam sujeitos aos direitos de seus respectivos titulares. Os créditos fornecidos nos feeds são apresentados junto às publicações quando disponíveis, com identificação do portal de origem. Os links identificam a origem e permitem acessar o conteúdo original. A presença de um conteúdo no Playfeed não significa que ele esteja em domínio público ou que haja licença geral para sua reprodução.</p>
      <p>As miniaturas podem ser redimensionadas para apresentação e armazenadas temporariamente em cache. O conteúdo próprio do GameBlast identificado sob <a href="https://creativecommons.org/licenses/by-sa/3.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 3.0</a> mantém a atribuição e as condições da licença aplicável; materiais de terceiros podem ter outras restrições. Consulte também os <a href="https://www.gameblast.com.br/p/termos-de-uso.html" target="_blank" rel="noopener noreferrer">termos do GameBlast</a>.</p>
      <p>A interface e os elementos próprios do Playfeed são protegidos pelas regras aplicáveis de propriedade intelectual, sem prejuízo das licenças de componentes de código aberto. Estes termos não concedem licença sobre materiais de terceiros.</p>
    </LegalSection>
    <LegalSection title="3. Correções, créditos e remoção de conteúdo">
      <p>Se você é titular de direitos, autor, representante de um portal ou identificou uma informação incorreta, envie uma solicitação a <LegalContact/>. Informe o link da notícia no Playfeed, o link original, o conteúdo relacionado e o motivo do pedido. Inclua apenas os dados necessários para analisarmos a solicitação e, quando aplicável, comprovar sua legitimidade.</p>
      <p>As solicitações serão analisadas e poderão resultar em correção, inclusão de crédito, remoção da miniatura ou suspensão da exibição do conteúdo, conforme o caso e os direitos aplicáveis.</p>
    </LegalSection>
    <LegalSection title="4. Jogos grátis e links externos">
      <p>As informações sobre ofertas vêm do GamerPower e são destinadas à consulta. O resgate ocorre nos canais indicados pelo serviço ou loja de origem. Preços, estoque, prazos, regiões, elegibilidade, plataformas e condições podem mudar. Confirme as condições antes de resgatar. O Playfeed não vende, distribui ou garante a entrega dos jogos.</p>
      <p>Ao acessar sites externos, você passa a se sujeitar às condições desses serviços. A inclusão de um link não representa endosso, parceria ou garantia de segurança.</p>
    </LegalSection>
    <LegalSection title="5. Uso adequado">
      <p>Use o serviço de forma lícita e respeite os direitos de outras pessoas. Não tente comprometer a disponibilidade, explorar vulnerabilidades, acessar recursos não autorizados ou realizar requisições automatizadas abusivas. Essas condições não impedem o exercício de direitos previstos em lei nem o uso de recursos públicos conforme suas respectivas licenças.</p>
    </LegalSection>
    <LegalSection title="6. Disponibilidade e responsabilidade">
      <p>O Playfeed busca manter o catálogo atualizado, mas as fontes podem atrasar, alterar ou remover suas publicações. Não garantimos disponibilidade ininterrupta, exatidão integral ou atualização instantânea de informações de terceiros. Em caso de falhas ou divergências, consulte a publicação original.</p>
      <p>Nada nestes termos exclui ou limita direitos ou responsabilidades cuja exclusão seja vedada pela legislação aplicável.</p>
    </LegalSection>
    <LegalSection title="7. Privacidade, publicidade e alterações">
      <p>O tratamento de dados é descrito na Política de Privacidade. O layout poderá reservar espaço para publicidade; na versão atual, não há rede de anúncios integrada. Se houver publicidade ou links comerciais no futuro, a apresentação e as políticas serão atualizadas conforme necessário.</p>
      <p>Estes termos podem ser revisados à medida que o serviço evoluir. A data de atualização estará publicada no início da página. Aplica-se a legislação brasileira, preservados os direitos e garantias legais dos usuários.</p>
    </LegalSection>
    <LegalSection title="8. Contato">
      <p>Para dúvidas, correções e solicitações sobre o serviço, entre em contato por <LegalContact/>.</p>
    </LegalSection>
  </LegalPage>;
}
