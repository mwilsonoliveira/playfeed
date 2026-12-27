import type { Metadata } from "next";
import { LegalPage, LegalSection } from "@/components/legal-page";
import { LegalContact } from "@/components/legal-contact";
import { legalContact } from "@/lib/legal-contact";

export const metadata: Metadata = {
  title: "Política de Privacidade — Playfeed",
  description: "Conheça os dados tratados pelo Playfeed, como são utilizados e como exercer seus direitos de privacidade.",
};

export default function PrivacyPage() {
  return <LegalPage title="Política de Privacidade" intro="Esta política explica como o Playfeed trata dados pessoais ao disponibilizar seu agregador de notícias e ofertas de jogos, considerando a Lei Geral de Proteção de Dados Pessoais (LGPD — Lei nº 13.709/2018)." other={{href:"/termos", label:"Leia também os Termos de Uso"}}>
    <LegalSection title="1. Quem somos">
      <p>O Playfeed é um portal independente de notícias de games e ofertas de jogos. O responsável pelo tratamento de dados no âmbito do portal é {legalContact.operator}. Para assuntos de privacidade, entre em contato por <LegalContact/>.</p>
    </LegalSection>
    <LegalSection title="2. Quais dados podem ser tratados">
      <p>O Playfeed não exige cadastro nem disponibiliza contas, comentários ou pagamentos próprios. Ainda assim, alguns dados podem ser tratados para o funcionamento do serviço:</p>
      <ul>
        <li><strong>Dados técnicos de acesso:</strong> endereço IP, data e hora, informações de navegador e dispositivo, páginas e rotas acessadas, erros e registros de segurança gerados pela infraestrutura de hospedagem.</li>
        <li><strong>Termos de busca e filtros:</strong> são enviados ao nosso serviço para exibir resultados e podem aparecer em registros técnicos. Evite inserir informações pessoais nas buscas.</li>
        <li><strong>Dados públicos de autoria:</strong> títulos, links, datas, nomes de autores e créditos disponíveis nos feeds dos portais de origem, quando necessários à identificação e atribuição do conteúdo.</li>
        <li><strong>Contato:</strong> se você nos enviar uma mensagem, podemos tratar o e-mail, o conteúdo da solicitação e as informações necessárias para respondê-la.</li>
      </ul>
      <p>Não solicitamos dados pessoais sensíveis para a navegação. Não envie dados sensíveis ou documentos desnecessários.</p>
    </LegalSection>
    <LegalSection title="3. Finalidades e bases legais">
      <p>Utilizamos os dados necessários para entregar o feed, responder a buscas e solicitações, preservar a disponibilidade e segurança, investigar falhas e identificar as fontes das notícias. O tratamento poderá se basear no legítimo interesse, quando cabível e observados os direitos dos titulares, no atendimento de solicitações e no cumprimento de obrigações legais ou exercício regular de direitos. Quando o consentimento for necessário, ele deverá ser solicitado de forma adequada.</p>
    </LegalSection>
    <LegalSection title="4. Cookies, publicidade e análise de acesso">
      <p>A versão atual do Playfeed não implementa rastreamento comportamental, publicidade de terceiros, cookies de marketing ou perfis de leitores. Recursos técnicos da hospedagem e do navegador, como cache e mecanismos estritamente necessários à segurança, podem ser utilizados. Os espaços de publicidade no layout são apenas reservas, sem rede de anúncios ativa.</p>
      <p>Se futuramente forem integrados serviços de análise ou publicidade, esta política será atualizada e serão disponibilizados os controles e solicitações de consentimento que se mostrarem aplicáveis.</p>
    </LegalSection>
    <LegalSection title="5. Serviços de terceiros e transferências internacionais">
      <p>A operação utiliza <a href="https://vercel.com/legal/privacy-notice" target="_blank" rel="noopener noreferrer">Vercel</a> para hospedagem da interface, <a href="https://render.com/privacy" target="_blank" rel="noopener noreferrer">Render</a> para a API e <a href="https://turso.tech/privacy-policy" target="_blank" rel="noopener noreferrer">Turso</a> para armazenar o catálogo de notícias e ofertas. O GitHub Actions executa rotinas de coleta. Esses provedores podem tratar dados técnicos ou metadados necessários a seus serviços e operar em outros países. Eventuais transferências internacionais devem observar os mecanismos previstos na LGPD.</p>
      <p>Ao seguir um link do portal, da loja ou do GamerPower, você navega em um serviço independente, sujeito às próprias políticas de privacidade. O Playfeed não controla os dados coletados nesses sites.</p>
    </LegalSection>
    <LegalSection title="6. Retenção, segurança e compartilhamento">
      <p>Os registros técnicos ficam sujeitos aos períodos de retenção dos serviços de hospedagem e às obrigações legais aplicáveis. Mensagens são mantidas pelo tempo necessário para tratar a solicitação e, quando pertinente, cumprir obrigações ou preservar direitos. Os metadados das notícias permanecem enquanto forem necessários para o catálogo, observados pedidos legítimos de correção ou remoção.</p>
      <p>Adotamos medidas técnicas e administrativas proporcionais, incluindo conexões HTTPS e acesso restrito à infraestrutura. Nenhum sistema é totalmente imune a incidentes. Não comercializamos dados pessoais de leitores; o compartilhamento se limita ao necessário para operação, cumprimento de obrigações ou exercício de direitos.</p>
    </LegalSection>
    <LegalSection title="7. Direitos dos titulares">
      <p>Nos termos da LGPD, você pode solicitar confirmação e acesso aos dados tratados, correção, anonimização, bloqueio ou eliminação de dados desnecessários ou tratados irregularmente, informações sobre compartilhamento e demais direitos aplicáveis, inclusive revogação de consentimento quando esta for a base utilizada. Alguns pedidos estão sujeitos a hipóteses legais de conservação.</p>
      <p>Solicite pelo contato <LegalContact/>. Poderemos pedir a verificação de identidade de forma proporcional à solicitação. Você também pode recorrer à <a href="https://www.gov.br/anpd/pt-br/assuntos/titular-de-dados" target="_blank" rel="noopener noreferrer">Autoridade Nacional de Proteção de Dados (ANPD)</a>.</p>
    </LegalSection>
    <LegalSection title="8. Atualizações e contato">
      <p>Esta política poderá ser atualizada à medida que o serviço evoluir. A data da revisão será indicada no início da página. Para dúvidas, pedidos de privacidade ou correção de informações, utilize <LegalContact/>.</p>
    </LegalSection>
  </LegalPage>;
}
