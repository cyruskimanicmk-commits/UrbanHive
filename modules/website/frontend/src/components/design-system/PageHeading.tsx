import type { ReactNode } from 'react'

type PageHeadingProps = {
  eyebrow: string
  title: string
  subtitle?: string
  actions?: ReactNode
}

export function PageHeading({
  eyebrow,
  title,
  subtitle,
  actions,
}: PageHeadingProps) {
  return (
    <section className="page-heading">
      <div>
        <p className="page-heading__eyebrow">{eyebrow}</p>
        <h1 className="page-heading__title">{title}</h1>
        {subtitle && <p className="page-heading__subtitle">{subtitle}</p>}
      </div>
      {actions && <div className="page-heading__actions">{actions}</div>}
    </section>
  )
}
