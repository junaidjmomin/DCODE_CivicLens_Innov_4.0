import { ThemeProvider } from '@/components/theme-provider'
import { Navbar } from '@/components/navbar'
import { HeroSection } from '@/components/hero-section'
import { FeaturesSection } from '@/components/features-section'
import { HowItWorksSection } from '@/components/how-it-works-section'
import { ReviewsSection } from '@/components/reviews-section'
import { ImpactMetricsSection } from '@/components/impact-metrics-section'
import { CTASection } from '@/components/cta-section'
import { Footer } from '@/components/footer'

function App() {
  return (
    <ThemeProvider defaultTheme="system" storageKey="civic-landing-theme">
      <div className="min-h-screen bg-background text-foreground">
        <Navbar />
        <main>
          <HeroSection />
          <FeaturesSection />
          <HowItWorksSection />
          <ReviewsSection />
          <ImpactMetricsSection />
          <CTASection />
        </main>
        <Footer />
      </div>
    </ThemeProvider>
  )
}

export default App
