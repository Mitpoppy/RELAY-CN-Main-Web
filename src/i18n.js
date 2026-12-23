import { computed, readonly, ref } from 'vue';

const STORAGE_KEY = 'relay-cn-locale';
const fallbackLocale = 'zh';
const locale = ref(loadLocale());
syncDocumentLocale(locale.value);

const messages = {
  zh: {
    common: {
      skipToContent: '跳转到主要内容',
      metaDescription: '围绕 Rusted Warfare 联机、服务器和社区资源，提供长期维护的服务入口与基础设施支持。',
      labelSeparator: '，',
      newWindowLabel: '新窗口打开',
      routeLoading: '页面加载中',
      routeLoadError: '页面加载失败，请刷新后重试。',
      reloadPage: '刷新重试',
    },
    nav: {
      home: '首页',
      about: '关于我们',
      links: '合作资源',
      maps: '地图站',
      projects: '公开项目',
      resources: '资源',
      tos: '用户服务条款',
      tosDesc: '服务责任边界与隐私说明',
      docs: '查看文档',
      docsDesc: '联机接入指南与准备工作',
      console: '进入控制台',
      expand: '展开导航',
      collapse: '收起导航',
      brandSubtitle: 'Rusted Warfare Service',
      language: '语言',
    },
    footer: {
      language: '切换语言',
      desc: '围绕 Rusted Warfare 联机、服务器和社区资源，提供长期维护的服务入口与基础设施支持。',
      products: '运营产品',
      relayCn: 'RELAY-CN',
      maps: '地图站',
      team: '团队',
      github: 'GitHub',
      docs: '查看文档',
      tos: '服务条款',
      contact: '联系我们',
      email: '邮箱',
      qq: '腾讯 QQ：1346535085',
      version: '版本 2026.05',
      copyright: '© 2026 NebulaPause.Group / RELAY-CN.Team All rights reserved.',
    },
    home: {
      heroKicker: 'MULTIPLAYER ACCESS',
      heroIssue: 'RELAY-CN SERVICE PORTAL',
      heroVolume: 'RUSTED WARFARE COMMUNITY',
      heroLine: '面向 Rusted Warfare 社区的联机服务与资源门户',
      heroLead: 'RELAY-CN 为铁锈战争玩家提供联机接入、地图资源与社区工具；服主和开发者也可以从这里找到服务入口与接入文档。',
      consoleCta: '进入控制台',
      consoleCtaDesc: '打开 RELAY-CN 控制台',
      docsCta: '查看接入文档',
      docsCtaDesc: '阅读 RELAY 接入说明与准备',
      foundationSummary: 'RELAY-CN 基础信息',
      founded: '成立',
      team: '团队',
      performance: 'Performance',
      performanceSummary: '运营能力摘要',
      performanceTitle: '运营规模与服务投入',
      performanceDesc: '以下数据来自长期运营积累，用于说明服务规模、使用频次和持续维护投入。',
      servedPlayers: '累计服务玩家人次',
      servedPlayersMajor: '2',
      servedPlayersUnit: '亿人次',
      servedPlayersValue: '2亿人次+',
      servedPlayersNote: '覆盖玩家访问、连接与联机场景',
      uplist: '累计 UpList 次数',
      uplistMajor: '1200',
      uplistUnit: '万次',
      uplistNote: '来自社区列表与房间发现请求',
      rooms: '累计房间次数',
      roomsMajor: '3000',
      roomsUnit: '万次',
      roomsNote: '覆盖联机大厅与房间会话记录',
      partnersEyebrow: 'Partners',
      partnersTitle: '合作伙伴 · 上游 · 设施供应商',
      partnersLabel: '合作伙伴',
      partnersDesc: 'RELAY-CN 与上游网络、云服务及基础设施伙伴协同建设服务能力，覆盖不同地区和网络环境下的接入需求。',
      serviceEyebrow: 'Service',
      serviceTitle: '联机接入、服务器与社区资源集中呈现',
      capabilityServer: '游戏服务器服务',
      capabilityServerText: '面向铁锈战争玩家与社区服，提供可直接接入的 RELAY 服务，降低接入配置与问题定位成本。',
      capabilityLatency: '低延迟互联',
      capabilityLatencyText: '通过多节点部署与合作网络优化跨区域连接，提升不同网络环境下的接入稳定性。',
      capabilityProjects: '服务端与创作工具',
      capabilityProjectsText: 'IronCore 帮助服主运行对局，TMX Web Edit 让地图作者在浏览器中编辑地形和任务。',
      capabilityMaps: '地图与资源入口',
      capabilityMapsText: '整合地图站、文档与公开项目，帮助玩家和社区团队快速完成接入准备。',
      docs: '文档',
      docsDesc: '了解 RELAY 服务说明、接入方式与使用前准备。',
      projects: '公开项目',
      projectsDesc: '按用途浏览游戏服务端、地图编辑器和开发工具。',
      maps: '地图站',
      mapsDesc: '进入 Rusted Warfare 地图资源站，浏览玩家生态内容。',
      serviceEntry: 'Resources',
      serviceEntryTitle: '服务文档、地图资源与公开项目',
      serviceEntryDesc: '第一次联机可以从接入文档开始。服主和地图作者可以在公开项目中找到对应的工具。',
      network: 'Network Coverage',
      networkTitle: '多节点部署支撑跨区域接入',
      networkDesc: 'RELAY-CN 通过节点部署、网络资源与基础设施协作提升连接质量，支持不同网络环境下的稳定接入。',
      worldMap: '节点覆盖示意图',
      nodeChengdu: '成都',
      nodeBeijing: '北京',
      nodeZhenjiang: '镇江',
      nodeShaoxing: '绍兴',
      nodeGuangzhou: '广州',
      nodeHongKong: '香港',
      globeFallback: '当前浏览器无法渲染画布，已显示静态地图',
      globeHint: '拖动旋转 · 点击节点聚焦',
    },
    about: {
      metaDescription: '了解 RELAY-CN 的维护团队、节点部署、服务范围与面向 Rusted Warfare 社区的长期运营目标。',
      eyebrow: 'About RELAY-CN',
      title: '关于 RELAY-CN 团队',
      desc: '我们为铁锈战争（Rusted Warfare）玩家维护中继接入和房间列表，也为服主、地图作者和客户端开发者制作工具。',
      panelLabel: '服务摘要',
      panelValue: 'NebulaPause / RELAY-CN',
      panelText: '团队自 2021 年起服务铁锈战争社区。从公开项目可以了解我们如何搭建游戏服务、制作地图工具和移植客户端。',
      metricsSummary: 'RELAY-CN 数据摘要',
      nodes: '节点',
      browseProjects: '浏览公开项目',
      workTitle: '团队在维护什么',
      workDesc: '一场社区对局需要能找到的房间、可以使用的地图，以及在不同设备上运行的客户端。我们的工作围绕这些需求展开。',
      multiplayer: '联机与房间',
      multiplayerText: '维护 RELAY 接入节点和接入文档，用 IronCore 支撑房间运行，用 BetterGameList 过滤列表中的广告。',
      creation: '地图与创作',
      creationText: '整理玩家地图资源，开发网页版 TMX 编辑器，让地图作者绘制地形、放置单位和配置任务触发器。',
      engineering: '客户端与底层工具',
      engineeringText: '探索铁锈战争在桌面和 Android 上的运行方式，为开发者提供界面接口、字节码映射和数值模拟工具。',
      contactTitle: '联系团队',
      contactText: '项目的使用问题可以从对应仓库开始。社区合作和团队事务可以直接联系负责人。',
      contactPerson: '团队负责人',
      email: '联系邮箱',
      organization: 'GitHub 组织',
    },
    projects: {
      title: '公开项目',
      metaDescription: '了解 RELAY-CN 的铁锈战争服务端、地图编辑器、客户端与开发工具，按用途访问公开仓库。',
      intro: '从给朋友架设房间，到制作一张地图，再到移植游戏客户端，下面这些项目记录了团队为铁锈战争社区做的工作。',
      allRepos: '查看全部公开仓库',
      imageAlt: '铁锈战争桌面客户端的单人对局，工程车位于画面下方，右侧显示建造菜单和小地图。',
      imageCaption: 'libGDX 桌面客户端 · Bridges Over Lava',
      imageSource: '截图来源',
      zoomHint: '点击查看大图',
      closePreview: '关闭大图预览',
      multiplayer: '联机与房间服务',
      creation: '地图与客户端',
      engineering: '引擎与开发工具',
    },
    links: {
      metaDescription: '集中访问 RELAY-CN 公开项目、地图资源站、接入文档与社区合作资源。',
      resources: 'Resources',
      title: '合作资源与常用入口',
      desc: '集中整理 RELAY-CN 公开项目、地图站、文档和社区合作站点，方便快速访问。',
      directory: 'Link Directory',
      directoryTitle: '社区资源目录',
      directoryDesc: '项目、地图资源、文档与社区合作站点集中在这里，方便玩家和开发者访问常用服务。',
      fancyName: 'Fancy-CN',
      fancyDesc: 'RELAY-幻想天域（CN）',
      rankName: 'Rank-CN',
      rankDesc: '小明排位（CN）',
      simpCloudName: 'SimpCloud',
      simpCloudDesc: '简幻云',
      githubName: 'RELAY-CN GitHub',
      githubDesc: '公开项目入口',
      mapsName: 'Rusted Warfare Maps',
      mapsDesc: '铁锈战争地图资源',
      docsName: 'RELAY 接入文档',
      docsDesc: '接入说明与准备',
    },
    tos: {
      metaDescription: '阅读 RELAY-CN 服务条款，了解用户责任、使用限制、隐私说明、服务终止与争议处理规则。',
      eyebrow: 'Terms of Service',
      title: '用户服务条款',
      desc: '欢迎使用 RELAY-CN 服务。以下条款用于界定服务边界、用户责任、使用限制与争议处理方式；使用前请仔细阅读。',
      panelLabel: '条款摘要',
      panelValue: 'RELAY-CN 服务',
      panelText: '适用于服务器服务、RELAY 接入及相关资源入口。',
      responsibility: 'Responsibility',
      responsibilityTitle: '使用服务前，请先确认责任边界。',
      responsibilityDesc: '本页说明用户责任、使用限制、隐私说明、服务终止、免责声明与争议解决等事项。',
      userResponsibility: '用户责任',
      accountSecurity: '注册与账户安全',
      accountSecurityText1: '使用免费服务通常不需要注册账户，但用户仍需对其当前 IP 下发起的操作承担责任。',
      accountSecurityText2: '使用付费服务时，用户需要注册账户，并确保提交的信息真实、准确、完整。用户应妥善保管账户信息，并对该账户下产生的所有活动负责。',
      compliance: '遵守法律法规',
      complianceText: '用户在使用本服务时，必须遵守所有适用的法律法规及平台规则。',
      restrictions: '使用限制',
      prohibited: '禁止行为',
      prohibitedText1: '用户不得使用本服务从事违法、欺诈、侵权或破坏服务稳定性的行为。',
      prohibitedText2: '禁止发布或传播淫秽、暴力、种族歧视、诽谤等不当内容。',
      prohibitedText3: '禁止滥用服务，包括但不限于发送垃圾信息、恶意骚扰其他用户，以及利用游戏或系统漏洞破坏正常秩序。',
      accountManagement: '账户管理',
      accountManagementText: '用户不得出售、转让或出租账户。每位用户仅允许注册一个账户；如发现多账户滥用行为，团队可采取相应限制措施。',
      privacy: '隐私说明',
      privacyText: '我们重视用户隐私，并仅在服务运行所需范围内处理相关信息。',
      termination: '服务终止',
      userTermination: '用户终止',
      userTerminationText: '用户可以随时停止使用本服务。如需处理账户相关事项，可联系 RELAY-CN 团队。',
      teamTermination: '团队终止',
      teamTerminationText: '如果用户违反本服务条款，团队有权在不事先通知的情况下限制、暂停或终止其服务使用权。',
      disclaimer: '免责声明',
      disclaimerText: '本服务按“现状”提供。团队不对服务的持续性、准确性或及时性作出绝对保证；因用户使用或无法使用本服务而导致的间接、偶然、特殊或后果性损害，团队不承担责任。',
      disputes: '争议解决',
      disputesText: '本服务条款受中华人民共和国大陆法律管辖。',
    },
    notFound: {
      metaDescription: '当前地址不存在或已移动，可返回 RELAY-CN 首页继续浏览联机服务、服务器与社区资源。',
      eyebrow: 'Page Not Found',
      title: '没有找到这个页面',
      desc: '你访问的地址不存在或已移动。可以返回首页，重新浏览 RELAY-CN 的服务入口与资源内容。',
      home: '返回首页',
    },
  },
  en: {
    common: {
      skipToContent: 'Skip to main content',
      metaDescription: 'A maintained service and infrastructure portal for Rusted Warfare multiplayer, servers, community resources, and public projects.',
      labelSeparator: ', ',
      newWindowLabel: 'opens in a new window',
      routeLoading: 'Loading page',
      routeLoadError: 'The page could not be loaded. Refresh to try again.',
      reloadPage: 'Refresh and retry',
    },
    nav: {
      home: 'Home',
      about: 'About',
      links: 'Partners',
      maps: 'Maps',
      projects: 'Projects',
      resources: 'Resources',
      tos: 'Terms of Service',
      tosDesc: 'Usage terms & privacy notice',
      docs: 'Documentation',
      docsDesc: 'Setup guides & access notes',
      console: 'Open Console',
      expand: 'Open navigation',
      collapse: 'Close navigation',
      brandSubtitle: 'Rusted Warfare Service',
      language: 'Language',
    },
    footer: {
      language: 'Change language',
      desc: 'A maintained service and infrastructure portal for Rusted Warfare multiplayer, servers, community resources, and public projects.',
      products: 'Products',
      relayCn: 'RELAY-CN',
      maps: 'Maps',
      team: 'Team',
      github: 'GitHub',
      docs: 'Documentation',
      tos: 'Terms of Service',
      contact: 'Contact',
      email: 'Email',
      qq: 'Tencent QQ: 1346535085',
      version: 'VER. 2026.05',
      copyright: '© 2026 NebulaPause.Group / RELAY-CN.Team All rights reserved.',
    },
    home: {
      heroKicker: 'MULTIPLAYER ACCESS',
      heroIssue: 'RELAY-CN SERVICE PORTAL',
      heroVolume: 'RUSTED WARFARE COMMUNITY',
      heroLine: 'A service and resource portal for the Rusted Warfare community.',
      heroLead: 'RELAY-CN provides relay access, map resources, and community tools for Rusted Warfare players. Server hosts and developers can find the services and documentation they need here.',
      consoleCta: 'Open Console',
      consoleCtaDesc: 'Open the RELAY-CN console',
      docsCta: 'Read Access Docs',
      docsCtaDesc: 'Read RELAY access instructions and preparation',
      foundationSummary: 'RELAY-CN basic information',
      founded: 'Founded',
      team: 'Team',
      performance: 'Performance',
      performanceSummary: 'Operational capability summary',
      performanceTitle: 'Operational Scale And Service Investment',
      performanceDesc: 'Long-running service data shows usage scale, request volume, and continued maintenance effort.',
      servedPlayers: 'Total player sessions served',
      servedPlayersMajor: '200',
      servedPlayersUnit: 'M sessions',
      servedPlayersValue: '200M+',
      servedPlayersNote: 'Across player access, routing, and multiplayer use',
      uplist: 'Total UpList submissions',
      uplistMajor: '12',
      uplistUnit: 'M UpList submissions',
      uplistNote: 'From community listing and room discovery requests',
      rooms: 'Total room sessions',
      roomsMajor: '30',
      roomsUnit: 'M room sessions',
      roomsNote: 'Across lobbies and room session records',
      partnersEyebrow: 'Partners',
      partnersTitle: 'Partners · Upstreams · Infrastructure Providers',
      partnersLabel: 'Partners',
      partnersDesc: 'RELAY-CN works with upstream networks, cloud platforms, and infrastructure partners to support access needs across regions and network environments.',
      serviceEyebrow: 'Service',
      serviceTitle: 'Multiplayer access, servers, and community resources in one portal.',
      capabilityServer: 'Game Server Services',
      capabilityServerText: 'Direct RELAY services for Rusted Warfare players and community servers, reducing setup and issue-triage costs.',
      capabilityLatency: 'Low-Latency Interconnect',
      capabilityLatencyText: 'Multi-node deployment and partner networks improve access stability across regions and network environments.',
      capabilityProjects: 'Server and creator tools',
      capabilityProjectsText: 'Hosts can run matches with IronCore. Map makers can edit terrain and missions in their browser with TMX Web Edit.',
      capabilityMaps: 'Maps And Resource Entry',
      capabilityMapsText: 'Maps, documentation, and public projects are organized together so players and communities can prepare access faster.',
      docs: 'Documentation',
      docsDesc: 'Read RELAY service notes, access methods, and preparation steps.',
      projects: 'Public Projects',
      projectsDesc: 'Browse game servers, map editors and developer tools by purpose.',
      maps: 'Maps',
      mapsDesc: 'Open the Rusted Warfare map resource site and browse player-created content.',
      serviceEntry: 'Resources',
      serviceEntryTitle: 'Service docs, map resources, and public projects.',
      serviceEntryDesc: 'Start with the access guide to get connected. Hosts and map makers can find tools for their work in the project directory.',
      network: 'Network Coverage',
      networkTitle: 'Multi-node deployment supports cross-region access.',
      networkDesc: 'RELAY-CN improves connection quality through node deployment, network resources, and infrastructure collaboration to support stable access across network environments.',
      worldMap: 'Node coverage map',
      nodeChengdu: 'Chengdu',
      nodeBeijing: 'Beijing',
      nodeZhenjiang: 'Zhenjiang',
      nodeShaoxing: 'Shaoxing',
      nodeGuangzhou: 'Guangzhou',
      nodeHongKong: 'Hong Kong',
      globeFallback: 'This browser cannot render the canvas, showing a static map',
      globeHint: 'Drag to rotate · Click a node to focus',
    },
    about: {
      metaDescription: 'Learn about RELAY-CN maintainers, node coverage, service scope, and long-term operations for the Rusted Warfare community.',
      eyebrow: 'About RELAY-CN',
      title: 'About the RELAY-CN team',
      desc: 'We maintain relays and room listings for Rusted Warfare players. We also build tools for the people who host matches, create maps and develop game clients.',
      panelLabel: 'Service Summary',
      panelValue: 'NebulaPause / RELAY-CN',
      panelText: 'We have served the Rusted Warfare community since 2021. Our public projects document our work on game servers, map editing and client ports.',
      metricsSummary: 'RELAY-CN data summary',
      nodes: 'Nodes',
      browseProjects: 'Browse public projects',
      workTitle: 'What we work on',
      workDesc: 'A community match starts with a room players can find, a map they can play and a client that runs on their device. These needs guide our work.',
      multiplayer: 'Multiplayer services',
      multiplayerText: 'We maintain relay nodes and connection guides, run game rooms with IronCore and filter ads from room listings with BetterGameList.',
      creation: 'Maps and creation',
      creationText: 'We collect community maps and develop a browser-based TMX editor where map makers can paint terrain, place units and set mission triggers.',
      engineering: 'Clients and developer tools',
      engineeringText: 'We work on desktop and Android clients, user interfaces, bytecode mappings and simulation tools for Rusted Warfare developers.',
      contactTitle: 'Contact the team',
      contactText: 'For questions about a project, start with its repository. For community partnerships or team enquiries, contact our team lead.',
      contactPerson: 'Team lead',
      email: 'Email',
      organization: 'GitHub organization',
    },
    projects: {
      title: 'Public projects',
      metaDescription: 'Explore RELAY-CN game servers, map editors, clients and development tools for Rusted Warfare, with links to their public repositories.',
      intro: 'Explore the projects we build for the Rusted Warfare community, from hosting a match for friends and designing a map to bringing the game to a new platform.',
      allRepos: 'View all public repositories',
      imageAlt: 'A single-player desktop match with a construction unit near the bottom, and the build menu and minimap on the right.',
      imageCaption: 'libGDX desktop client · Bridges Over Lava',
      imageSource: 'Image source',
      zoomHint: 'Click to enlarge',
      closePreview: 'Close image preview',
      multiplayer: 'Multiplayer services',
      creation: 'Maps and clients',
      engineering: 'Engine and developer tools',
    },
    links: {
      metaDescription: 'Access RELAY-CN public projects, map resources, documentation, and community partner links from one directory.',
      resources: 'Resources',
      title: 'Partner resources and common entries.',
      desc: 'RELAY-CN public projects, map resources, documentation, and community partner sites in one place.',
      directory: 'Link Directory',
      directoryTitle: 'Community resource directory.',
      directoryDesc: 'Projects, map resources, documentation, and community partner sites are grouped here for quick access by players and developers.',
      fancyName: 'Fancy-CN',
      fancyDesc: 'RELAY-Fantasy Realm (CN)',
      rankName: 'Rank-CN',
      rankDesc: 'Xiaoming Ranking (CN)',
      simpCloudName: 'SimpCloud',
      simpCloudDesc: 'SimpCloud hosting',
      githubName: 'RELAY-CN GitHub',
      githubDesc: 'Public project entry',
      mapsName: 'Rusted Warfare Maps',
      mapsDesc: 'Rusted Warfare map resources',
      docsName: 'RELAY Access Docs',
      docsDesc: 'Access notes and preparation',
    },
    tos: {
      metaDescription: 'Read RELAY-CN terms covering user responsibilities, usage restrictions, privacy notes, service termination, and dispute handling.',
      eyebrow: 'Terms of Service',
      title: 'Terms of Service',
      desc: 'Welcome to RELAY-CN. These terms define service boundaries, user responsibilities, usage limits, and dispute handling. Please read them before use.',
      panelLabel: 'Policy Summary',
      panelValue: 'RELAY-CN Service',
      panelText: 'Applies to server services, RELAY access, and related resource entry points.',
      responsibility: 'Responsibility',
      responsibilityTitle: 'Confirm responsibility boundaries before using the service.',
      responsibilityDesc: 'This page explains user responsibilities, restrictions, privacy notes, termination, disclaimers, and dispute resolution.',
      userResponsibility: 'User Responsibilities',
      accountSecurity: 'Registration And Account Security',
      accountSecurityText1: 'Free services usually do not require an account, but users remain responsible for actions initiated from their current IP address.',
      accountSecurityText2: 'Paid services require account registration with truthful, accurate, and complete information. Users must protect account credentials and are responsible for all account activity.',
      compliance: 'Legal Compliance',
      complianceText: 'Users must comply with all applicable laws, regulations, and platform rules while using the service.',
      restrictions: 'Usage Restrictions',
      prohibited: 'Prohibited Conduct',
      prohibitedText1: 'Users may not use the service for illegal, fraudulent, infringing, or service-disrupting activity.',
      prohibitedText2: 'Obscene, violent, discriminatory, defamatory, or otherwise inappropriate content is prohibited.',
      prohibitedText3: 'Service abuse is prohibited, including spam, harassment, and exploiting games or systems to disrupt normal order.',
      accountManagement: 'Account Management',
      accountManagementText: 'Users may not sell, transfer, or rent accounts. Each user may register one account; abuse through multiple accounts may result in restrictions.',
      privacy: 'Privacy Notice',
      privacyText: 'We value user privacy and process related information only within the scope needed for service operation.',
      termination: 'Service Termination',
      userTermination: 'User Termination',
      userTerminationText: 'Users may stop using the service at any time. Contact the RELAY-CN team for account-related matters.',
      teamTermination: 'Team Termination',
      teamTerminationText: 'If users violate these terms, the team may restrict, suspend, or terminate service access without prior notice.',
      disclaimer: 'Disclaimer',
      disclaimerText: 'The service is provided as is. The team does not make absolute guarantees about continuity, accuracy, or timeliness, and is not liable for indirect, incidental, special, or consequential damages caused by use or inability to use the service.',
      disputes: 'Dispute Resolution',
      disputesText: 'These terms are governed by the laws of mainland China.',
    },
    notFound: {
      metaDescription: 'This address does not exist or has moved. Return to RELAY-CN to continue browsing services and community resources.',
      eyebrow: 'Page Not Found',
      title: 'This page cannot be found.',
      desc: 'The address may be incorrect or the page may have moved. Return home to continue browsing RELAY-CN services and resources.',
      home: 'Back home',
    },
  },
};

function isSupportedLocale(value) {
  return value === 'en' || value === 'zh';
}

function loadLocale() {
  const storage = getLocaleStorage();
  if (!storage) {
    return fallbackLocale;
  }

  try {
    const stored = storage.getItem(STORAGE_KEY);
    return isSupportedLocale(stored) ? stored : fallbackLocale;
  } catch {
    return fallbackLocale;
  }
}

function getLocaleStorage() {
  if (typeof window === 'undefined') {
    return null;
  }

  try {
    // 浏览器隐私策略可能让 localStorage getter 抛异常，语言默认值不能阻断页面初始化。
    return window.localStorage;
  } catch {
    return null;
  }
}

function persistLocale(nextLocale) {
  const storage = getLocaleStorage();
  if (!storage) {
    return;
  }

  try {
    storage.setItem(STORAGE_KEY, nextLocale);
  } catch {
    // 存储失败时保留本次内存态语言，避免交互被浏览器策略打断。
  }
}

function syncDocumentLocale(nextLocale) {
  if (typeof document === 'undefined') {
    return;
  }

  // 同步文档语言，确保浏览器翻译与辅助技术使用当前界面语言。
  document.documentElement.lang = nextLocale;
}

function resolveMessage(path) {
  // 翻译键只访问词典自身的内容，避免继承属性被当作文案返回。
  const lookup = (dictionary) => path.split('.').reduce(
    (value, key) => value != null && Object.hasOwn(value, key) ? value[key] : undefined,
    dictionary,
  );
  return lookup(messages[locale.value])
    ?? lookup(messages[fallbackLocale])
    ?? path;
}

/**
 * 访问应用共享的中英文语言状态；多次调用不会创建独立语言实例。
 * 浏览器中切换会同步 document.documentElement.lang 并尝试持久化；浏览器禁止存储时仍保留本次内存态语言。
 * @returns {{locale: import('vue').DeepReadonly<import('vue').Ref<string>>, isEnglish: import('vue').ComputedRef<boolean>, setLocale: function(string): void, toggleLocale: function(): void, t: function(string): *}} 只读语言状态、是否英文，以及切换和词条查询方法。
 */
export function useI18n() {
  /**
   * 按点分隔的键查询词典自身属性，依次使用当前语言、回退语言、原始键。
   * @param {string} path 词条路径。
   * @returns {*} 词条值；缺失时返回 path。
   */
  const t = (path) => resolveMessage(path);
  const currentLocale = readonly(locale);
  const isEnglish = computed(() => locale.value === 'en');

  /**
   * 切换共享语言；仅接受 zh 和 en，其余值忽略。
   * @param {string} nextLocale 目标语言代码。
   * @returns {void}
   */
  const setLocale = (nextLocale) => {
    if (!isSupportedLocale(nextLocale)) {
      return;
    }
    locale.value = nextLocale;
    syncDocumentLocale(nextLocale);
    persistLocale(nextLocale);
  };

  /**
   * 在 zh 和 en 之间切换，并沿用 setLocale 的文档语言同步与持久化行为。
   * @returns {void}
   */
  const toggleLocale = () => {
    setLocale(locale.value === 'zh' ? 'en' : 'zh');
  };

  return {
    locale: currentLocale,
    isEnglish,
    setLocale,
    toggleLocale,
    t,
  };
}
