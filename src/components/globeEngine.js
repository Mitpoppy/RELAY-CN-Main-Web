import { geoGraticule10, geoInterpolate, geoOrthographic, geoPath } from 'd3-geo';
import { feature } from 'topojson-client';
import landTopology from 'world-atlas/land-110m.json';

// 独立 chunk：将 d3-geo 与世界陆地拓扑数据从首屏主包拆出，
// 仅在首页地球进入视口（或用户交互）时按需加载，所有子页零额外开销。
const land = feature(landTopology, landTopology.objects.land);
const graticule = geoGraticule10();

export const createGlobeEngine = (ctx) => {
  const projection = geoOrthographic().clipAngle(90);
  const path = geoPath(projection, ctx);
  return { projection, path, land, graticule, geoInterpolate };
};
