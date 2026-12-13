// robots.txt : règles et décisions dans shared/utils/robots.ts.
import { texteRobots } from '#shared/utils/robots'

export default defineEventHandler((event) => {
  setHeader(event, 'Content-Type', 'text/plain; charset=utf-8')
  return texteRobots(urlSite(event))
})
