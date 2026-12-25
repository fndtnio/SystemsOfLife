
# Defend

What is the problem? 

The human body is 10 of millions of cells, but we also house an approximate even number of bacteria. We are roughly 1 to 1 human cells and
bacteria. Which is wild on its own.

So the body is a giant ecosystem with other things coming and going. 

Without an immune system the world is a threat. 

|  |  |  |
|---|---|---|
| Bacteria | Consume resources, multiply, invade tissues and sometimes produce toxins | Uncontrolled resource consumption |
| Viruses | Hijack cellular machinery to manufacture copies of themselves | Malicious code executing on your infrastructure |
| Fungi | Grow, colonise surfaces and potentially invade tissues | Uncontrolled growth through infrastructure |
| Protozoa | Live within or between cells, consuming resources and sometimes destroying cells | Parasitic processes |
| Parasitic worms | Feed on nutrients, blood or tissue and sometimes cause physical obstruction | Unauthorised resource extraction |
| Cancer cells | Ignore growth controls, consume resources and invade other tissues | A previously trusted component going rogue |
| Toxins | Interfere with the operation of biological machinery | Sabotage |
| Damaged and dead cells | Leave debris, release potentially harmful contents and disrupt surrounding tissue | Failed components requiring removal |

## Bacteria

good
neutral
bad

## Virus

 Mostly neutral to you: most of the viruses in your body infect your bacteria, not your cells. There are trillions of them in your gut. A few others do infect human cells, in nearly everyone, with no known illness.
- Harmful: flu, colds, norovirus from that bad meal, and so on.
- Dormant: the herpes family is the classic example. Chickenpox virus hides in your nerve cells for decades and can come back as shingles. Epstein-Barr virus (the cause of mono) sits quietly in over 90% of adults. Quiet isn't always harmless, though: Epstein-Barr is linked to some cancers and to multiple sclerosis.
- Helpful: 

## Self

### How they harm you
### A. Consume your resources
### B. Multiply without permission

Bacteria can grow at insane rates, unchecked they will take over.

### C. Hijack your machinery
### D. Interfere with normal operation
### E. Destroy the infrastructure
## F. Break the rules of cooperation
Cancer


That being said many things are necessary, or helpful. 

Bacteria in your gut is needed for digestion. In your blood stream, very bad.

|  |  |  |
|---|---|---|
| Human cell | Dividing to repair a wound | Desirable |
| Human cell | Dividing uncontrollably | Dangerous |
| Human cell | Manufacturing its normal proteins | Desirable |
| Human cell | Manufacturing viruses | Dangerous |
| Foreign protein | Part of your breakfast | Usually harmless |
| Foreign protein | A bacterial toxin | Potentially lethal |



## The Immune System as a Design Problem

This isn't just a biology question but a general engineering problem. You have a system that by necessity can't be locked down.

A building, a computer system, a human body. How do you let it do its normal business while stopping threats?

Even putting all the surface area aside you have to breathe in ~10,000 liters of air per day that can carry millions of microbes.

We often think of skin as our defense but your lungs have about 35 times more surface area than your skin. 

How do you detect friend or foe while still letting things in. 

There are about 1,400 species are known to make humans sick. That is the group of species but each subspecies can come in
new variants all the time. 



Build a security layer for a distributed system with ~ 10¹³ nodes.


The threat model is open. Attackers include things that did not exist when the code was written.
There's no complete threat list and can't be as new things are constantly arising.
Attackers mutate faster than you can ship updates.
False positives destroy the nodes you are protecting.




The core problem: things get in and multiply, and some of the body's own cells go wrong. Either can kill the host.

The nine requirements:
- There is no central authority, must be a totally distributed system.
- Detect the unknown and completely new. 
- Do no harm to the host.
- Don't harm friends. Gut bacteria, food, etc.
- Don't harm pregnancy.
- Be fast. Some bacteria double every 20 minutes.
- Cover everything, at every depth.
   - The borders: roughly 2 square meters of skin, 30 of gut and 70 of lung.
   - Every tissue behind them, and the 5 liters of blood moving between them.
   - The inside of the host's own cells, where a threat cannot be seen
     directly.
7. Remember, for up to 80 years.
8. Clean up and handle dead cells. Hundreds of billions of cells die every day and must be cleared without raising an alarm.
9. Work from day one.


# So what do you do

With a lot of complex problems there is often not one single solution. You need to break it up into multiple things.

So in this case layers of security.

## Physical Perimeter security


 Physical and chemical barriers 
 Perimeter security 
 Skin, mucus, cilia, stomach acid, antimicrobial substances 

We contain a lot of perimeter.

Skin, lungs, eyes, and stomach. We need to take in air, light to see, food and water.

Skin is constantly interacting with the world. 

Not only take in food and water but filter out the useful parts.

 But here is the question. If everything is basically cells even at the perimeter how can you build a wall?


- Skin: Cells become the wall, sacrificing themselves in the process.
- Stomach: Cells manufacture a protective chemical environment.
- Airways: Cells manufacture and operate a cleaning system.
- Deep lungs: Cells physically patrol the surface.

:::laufbild boundary

##  Innate immunity 

 Built-in detection and response | Macrophages, neutrophils, natural killer cells, complement, inflammation |

## Adaptive immunity 

Specific recognition and acquired memory | B cells, T cells, antibodies, memory cells |



