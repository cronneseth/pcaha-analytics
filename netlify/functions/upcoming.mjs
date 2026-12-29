// Serve the public Actions output as XML on the verified domain.
export const config = {path: '/upcoming-tournaments.xml'}
export default async () => {
  try {
    const res = await fetch('https://raw.githubusercontent.com/cronneseth/pcaha-analytics/refs/heads/tournament-index/upcoming.xml', {signal: AbortSignal.timeout(6000)})
    if (!res.ok) throw Error()
    const xml = await res.text()
    if (!xml.includes('<urlset') || !xml.includes('<url>')) throw Error()
    return new Response(xml, {headers: {'Content-Type': 'application/xml; charset=utf-8', 'Cache-Control':'public, max-age=300'}})
  } catch {
    return new Response(null, {status:302, headers:{Location:'https://rinkrank.net/tournament-sitemap.xml','Cache-Control':'no-store'}})
  }
}
