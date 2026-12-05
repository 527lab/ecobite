// 商品類別：中文名稱與顏色（Tailwind class 需寫完整字串）
export const CATEGORY_META = {
  bakery: { label: '麵包烘焙', classes: 'bg-amber-100 text-amber-800', color: '#d97706' },
  bento: { label: '便當正餐', classes: 'bg-orange-100 text-orange-800', color: '#ea580c' },
  drink: { label: '飲品', classes: 'bg-sky-100 text-sky-800', color: '#0284c7' },
  snack: { label: '點心小食', classes: 'bg-pink-100 text-pink-800', color: '#db2777' },
  blindbox: { label: '惜食盲盒', classes: 'bg-violet-100 text-violet-800', color: '#7c3aed' },
}

export const categoryMeta = (key) =>
  CATEGORY_META[key] || { label: key, classes: 'bg-stone-100 text-stone-700', color: '#78716c' }
