# Chapter 4: Deep Learning Fundamentals

A hallway has two light switches, one at each end. The rule is simple: the light should be on when exactly one switch is up, so that flipping either switch toggles it. Anyone who has lived in a house with this wiring knows the rule works. Now try to write it the way Chapter 3 taught: give each switch a weight, add the two weighted values together, and turn the light on when the total passes a cutoff. Try every weight and cutoff you like. It cannot be done. If either switch alone is enough to push the total over the line, then both together push it further over, and the light comes on exactly when it should be off.

That tiny puzzle is the whole motivation for this chapter. The models of Chapter 3 draw one straight boundary through the data, and the world rarely cooperates. A photo of a cat is not "more cat" in any single pixel; the evidence lives in combinations of pixels, combinations of combinations, and so on up. For decades, engineers handled this by hand-crafting features (stroke counts, edge detectors) and feeding them to linear models. Deep learning replaces the hand-crafting with layers of simple units that build their own features, stacked deep enough to untangle problems like the hallway switches and, eventually, language and images.

This chapter assembles the toolbox in order: the basic unit and how stacking it solves the switch puzzle (4.1), what makes stacking worthwhile (4.2), how such a network learns (4.3), and the practical machinery for training it well (4.4 to 4.7). The last four sections introduce the classic architectures that came before transformers (4.8 to 4.11), whose ideas still echo through everything in Part II.

---

## 4.1 Perceptron and multilayer perceptron

### The vocabulary

Everything starts with one small computing unit. An **artificial neuron** takes several numbers in, multiplies each by its own **weight**, adds them up together with one extra number called the **bias**, and passes the total through a rule that decides what to output. The weighted total is usually called *z*, so *z = w₁x₁ + w₂x₂ + ... + b*. The rule that turns *z* into the output is the **activation function**. (This bias is simply an adjustable offset, the intercept from linear regression. It has nothing to do with the statistical bias of Chapter 3.6.)

The earliest activation function was a hard switch called the **step function**: output 1 if *z* is above zero, otherwise 0. A neuron with a step activation, trained by a simple correction rule, is a **perceptron**. The rule is almost embarrassingly direct. Show the perceptron an example, and if its answer is right, change nothing. If it is wrong, nudge every weight by the learning rate times the error times that weight's input, where the error is +1 if the answer should have been 1 and −1 if it should have been 0. One full pass through the training data is called an **epoch**, and training repeats epochs until a pass produces no mistakes.

The closest neighbour is logistic regression from 3.4, which has the same weighted sum but squashes it with a smooth sigmoid instead of a hard step, so that its output is a probability and its loss has a usable slope. The perceptron gives a flat yes or no and learns only when it errs.

A single neuron can only separate the world with one straight line (or flat plane, in more dimensions). Data for which such a line exists is called **linearly separable**. To go beyond that, neurons are arranged in **layers**: an **input layer** that just holds the raw numbers, one or more **hidden layers** of neurons whose outputs nobody sees directly, and an **output layer** that produces the answer. When every neuron in one layer connects to every neuron in the next, and data flows strictly forward with no loops, the layer is called **dense** (or fully connected) and the whole network **feedforward**. A feedforward network of dense layers is a **multilayer perceptron**, or **MLP**. The name is historical: modern MLPs almost never use step activations, but the name stuck.

| | Output rule | Layers | Learns by |
|---|---|---|---|
| Perceptron | Hard step (0 or 1) | One neuron | Correcting its mistakes |
| Logistic regression | Sigmoid (probability) | One neuron | Gradient descent on cross-entropy |
| MLP | Any activation, per layer | Several, with hidden layers | Gradient descent via backpropagation (4.3) |

### At the whiteboard

**A single neuron on a simple task.** Take the AND function: the output should be 1 only when both inputs are 1. Start with weights (0, 0), bias 0 and learning rate 1, and sweep the four cases in order.

- Case (0,0), target 0: *z* = 0, so the step outputs 0. Correct, no change.
- Cases (0,1) and (1,0), target 0: both give *z* = 0, output 0. Correct.
- Case (1,1), target 1: *z* = 0, output 0. Wrong by +1, so both weights and the bias increase by 1, giving weights (1,1) and bias 1.

The second epoch starts with the neuron now too eager. Case (0,0) gives *z* = 1, output 1, but the target is 0, so the bias drops to 0. Case (0,1) gives *z* = 1, again wrong, so the second weight and the bias each drop by 1, leaving weights (1,0) and bias −1. Case (1,0) is fine. Case (1,1) gives *z* = 0, output 0 where 1 was wanted, so the weights rise to (2,1) and the bias to 0. The process keeps adjusting, and in my run it stopped making mistakes at epoch 6 with weights (2,1) and bias −2. Check it: only the input (1,1) gives a positive total (2 + 1 − 2 = 1), and the other three give 0 or less.

```text
 inputs        weights          sum + bias      activation
 x1 ----(w1)---\
                 >---  z = w1*x1 + w2*x2 + b  --->  step(z)  --> 0 or 1
 x2 ----(w2)---/
```

**The wall.** Now try the hallway puzzle, formally the **XOR** function (exclusive or: output 1 when the inputs differ). Plot the four cases on a grid with the target in parentheses:

```text
 x2
  1 |  (1)             (0)
    |  at (0,1)        at (1,1)
    |
  0 |  (0)             (1)
    |  at (0,0)        at (1,0)
    +------------------------> x1
       0                1
```

No straight line puts the two 1s on one side and the two 0s on the other. A short argument shows why. Suppose a line did put (0,1) and (1,0) on the positive side. The midpoint of those two points, (0.5, 0.5), would then also be on the positive side, because a line cannot cut a straight segment in the middle without cutting its ends too. But (0,0) and (1,1), which must be on the negative side, have the very same midpoint. One point cannot be on both sides. When I ran the perceptron rule on XOR it never converged, still making mistakes after 1,000 epochs.

**Stacking to the rescue.** Add a hidden layer of two neurons. Let the first compute OR (on if either input is on) and the second compute AND (on only if both are). The output neuron then says "OR but not AND", which is exactly XOR.

```text
 x1 ---+--------> [h1: OR ] ---(+1)---\
       |    \  /                       >--> [out] --> XOR
       |     \/                        |   fires if h1 - h2 > 0.5
 x2 ---+----> /\ [h2: AND] ---(-1)----/
```

| x1, x2 | h1 (OR) | h2 (AND) | Output (h1 − h2 − 0.5 > 0) |
|---|---|---|---|
| 0, 0 | 0 | 0 | 0 |
| 0, 1 | 1 | 0 | 1 |
| 1, 0 | 1 | 0 | 1 |
| 1, 1 | 1 | 1 | 0 |

What the hidden layer really did is re-describe the inputs. In the new coordinates (h1, h2), the four cases land at (0,0), (1,0), (1,0) and (1,1), and now a single line separates the 1s from the 0s. This is the central idea of deep learning in miniature: hidden layers transform the data into a representation where the final, simple step becomes easy. Each deeper layer can build on the features the layer below found.

```python
# Tested: output matches the text (AND converges at epoch 6; XOR never does)
import numpy as np
step = lambda z: (z > 0).astype(int)

def train_perceptron(X, y, lr=1.0, max_epochs=1000):
    w, b = np.zeros(X.shape[1]), 0.0
    for epoch in range(1, max_epochs + 1):
        mistakes = 0
        for xi, yi in zip(X, y):
            err = yi - int(xi @ w + b > 0)        # +1, 0 or -1
            if err:
                w += lr * err * xi; b += lr * err; mistakes += 1
        if mistakes == 0:
            return w, b, epoch
    return w, b, None                              # never converged

X = np.array([[0,0],[0,1],[1,0],[1,1]], float)
print(train_perceptron(X, np.array([0,0,0,1])))   # AND -> w=[2,1], b=-2, epoch 6
print(train_perceptron(X, np.array([0,1,1,0])))   # XOR -> ..., None

# Hand-built two-layer network for XOR
W1, b1 = np.array([[1,1],[1,1]], float), np.array([-0.5, -1.5])   # OR, AND
W2, b2 = np.array([1, -1], float), -0.5
print(step(step(X @ W1.T + b1) @ W2 + b2))        # [0 1 1 0]
```

**A realistic production size.** Handwritten-digit recognition is the classic benchmark. Each image is 28 by 28 pixels, so the input layer holds 784 numbers. Suppose one hidden layer of 128 neurons and an output layer of 10 neurons, one per digit, whose scores pass through a softmax (3.4) to give probabilities. Counting parameters is simple: a dense layer with *n* inputs and *m* neurons has *n × m* weights plus *m* biases. The hidden layer has 784 × 128 + 128 = 100,480 parameters, the output layer has 128 × 10 + 10 = 1,290, and the network has 101,770 in total (checked by code). A plain logistic regression straight from pixels to digits would have only 7,850. The extra capacity is what pays for the hidden layer's learned features, and it is also why overfitting (3.6) and regularization (3.7) matter far more here.

### The story behind the name

The perceptron has a more dramatic history than any other object in this chapter. In July 1958 the US Office of Naval Research unveiled Frank Rosenblatt's perceptron to the press. Rosenblatt was a psychologist working at the Cornell Aeronautical Laboratory in Buffalo, and the New York Times headline ran "New Navy Device Learns by Doing". The coverage went much further than the hardware could justify, describing a machine that would one day walk, talk, see, write, reproduce itself and be conscious of its own existence. Rosenblatt's hardware version, the Mark I Perceptron, was a visual pattern classifier, and it now sits in the Smithsonian.

In 1969 Marvin Minsky and Seymour Papert published *Perceptrons*, a mathematical analysis of what single-layer perceptrons can and cannot do. Its XOR example became the best-known limitation, and the book is widely credited with a sharp drop in interest and funding for neural-network research.

Here is the misconception worth correcting, because it is repeated constantly: the book did not prove that multilayer networks cannot learn XOR. Minsky and Papert already knew a multilayer network could compute it, exactly as in the whiteboard above. The real obstacle was that nobody yet had a practical method for training the weights of hidden layers, because the perceptron's correction rule only knows how to fix a neuron whose output is directly visible. Solving that is the job of backpropagation in 4.3.

Mathematicians later showed that hidden layers are far more than a trick for XOR. Cybenko in 1989 proved that a network with a single hidden layer of sigmoid neurons can approximate any continuous function on a bounded region as closely as desired, and Hornik in 1991 extended the result to a much wider family of activation functions. This is the **universal approximation theorem**. Read it carefully, though. It promises that a good set of weights exists. It says nothing about how many hidden neurons are needed (the number can be astronomically large) or whether training will ever find those weights. So it does not mean "one hidden layer is all anyone needs", which is the second misconception to retire. Why practitioners stack many layers anyway is a question the later sections of this chapter keep returning to.

One last misconception: the MLP is not a museum piece. The feed-forward block inside every transformer layer (Chapter 6.5) is an MLP, so the object introduced here will be sitting inside the largest language models of Part II.

Before moving on, one detail from the whiteboard needs fixing. The step function used here is a hard switch whose slope is zero everywhere except at a single jump, and gradient descent needs slopes to follow, which is why modern networks swap in smoother activations, the subject of the next section.

---

## 4.2 Activation functions

### The vocabulary

Suppose you add a second layer to a network to make it more powerful, and the accuracy does not move at all. The cause is not a bug. Without a bend somewhere, two layers are secretly one. A layer without any activation computes a weighted sum, and a weighted sum of weighted sums is just another weighted sum, so the network collapses into a single linear model no matter how many layers were stacked (I checked this numerically: two linear layers gave exactly the same output as one combined layer). The bend is the job of the **activation function**, a simple nonlinear rule applied to each neuron's weighted sum *z*. A function is **nonlinear** if its graph is not a straight line, which is what lets stacked layers build curved decision boundaries instead of collapsing.

A second problem hides behind the first. Training needs the slope of the loss with respect to every weight, and for weights deep in the network that slope is computed by multiplying slopes together, layer after layer, working backward from the output (the chain rule of Chapter 2.2.3). If each slope in that chain is smaller than one, the product shrinks fast, and the early layers receive almost no learning signal. This is the **vanishing gradient** problem. It is closely tied to **saturation**: a neuron saturates when its input is so large or so negative that its output has flattened out, so nudging the input barely changes the output, and the slope there is nearly zero.

The standard activation functions, each born to fix a flaw in the one before:

- **Sigmoid**, *1 / (1 + e⁻ᶻ)*, squashes any input into (0, 1). It is the function from 3.4.
- **Tanh**, the hyperbolic tangent, is a stretched sigmoid with outputs in (−1, 1) and a center at zero.
- **ReLU** (rectified linear unit), *max(0, z)*, outputs zero for negative inputs and passes positive inputs through unchanged.
- **Leaky ReLU** replaces ReLU's flat zero with a tiny slope (commonly 0.01) for negative inputs.
- **GELU** (Gaussian error linear unit), *z × Φ(z)*, where Φ is the chance that a standard bell-curve random number falls below *z*, is a smooth cousin of ReLU.
- **SiLU** (also called Swish), *z × sigmoid(z)*, is another smooth ReLU relative.
- **Gated variants** such as **SwiGLU** run two parallel projections of the input and multiply them together, with one acting as a **gate**, a learned dial between "let nothing through" and "let everything through".

| Function | Output range | Slope behaviour | Typical home today |
|---|---|---|---|
| Sigmoid | (0, 1) | At most 0.25, near 0 at the extremes | Output probabilities, gates |
| Tanh | (−1, 1) | At most 1, near 0 at the extremes | Recurrent networks (4.9) |
| ReLU | [0, ∞) | Exactly 1 for z > 0, exactly 0 for z < 0 | Convolutional networks, simple MLPs |
| Leaky ReLU | (−∞, ∞) | 1 for z > 0, small for z < 0 | When dead neurons are a worry |
| GELU / SiLU | Slightly below 0 up to ∞ | Smooth, nonzero almost everywhere | Transformers |
| SwiGLU | Gated, unbounded | Smooth | Many recent language models |

A separate choice is the activation on the output layer, which depends on the task rather than on depth. Regression usually needs none (the identity, so the output can be any number), binary classification uses a sigmoid, and multi-class classification uses the softmax from 3.4. Hidden-layer activations and output-layer activations answer different questions.

### At the whiteboard

**Toy case: a bend rescues XOR.** Recall the hallway puzzle. With ReLU in the hidden layer, two hidden neurons are enough: *h1 = ReLU(x1 + x2)*, *h2 = ReLU(x1 + x2 − 1)*, and the output is *h1 − 2 × h2*. The four cases give 0, 1, 1 and 0 (checked by code). Unlike the step function of 4.1, this network has useful slopes almost everywhere, so gradient descent can adjust it.

Here are the functions at a few inputs, computed by code:

| z | Sigmoid | Tanh | ReLU | Leaky ReLU | GELU | SiLU |
|---|---|---|---|---|---|---|
| −2 | 0.119 | −0.964 | 0 | −0.02 | −0.046 | −0.238 |
| 0 | 0.500 | 0 | 0 | 0 | 0 | 0 |
| 2 | 0.881 | 0.964 | 2 | 2 | 1.954 | 1.762 |

**Why sigmoid chokes deep networks.** The slope of a sigmoid is *σ(z) × (1 − σ(z))*. It peaks at 0.25 when *z* = 0, and by *z* = 3 it has fallen to 0.045. Each layer a gradient passes through on its way back multiplies it by a slope like that. Even in the most generous case, where every neuron sits at its peak and every weight is exactly 1, ten layers shrink the learning signal by a factor of 0.25¹⁰, about 0.000001. The first layer then learns roughly a million times more slowly than the last. Tanh peaks at a slope of 1, which helps, but it saturates just as badly: at *z* = 2 its slope is 0.07.

```text
 learning signal flowing backward through sigmoid layers
 (best case: every neuron at its steepest, weights = 1)

 loss ----> layer 10 ---> layer 9 ---> layer 8 ---> ... layer 1
   1.0       0.25          0.0625       0.0156           ~0.000001
             x0.25         x0.25        x0.25            (nothing left)
```

**What ReLU changes.** For any positive input, ReLU's slope is exactly 1, so the signal passes backward unchanged instead of being taxed at every layer. It is also nearly free to compute, just a comparison with zero. The price is a failure mode called a **dead neuron**: if a neuron's input is negative for every training example, its slope is zero everywhere, no learning signal reaches its weights, and it stays dead forever. I built a neuron with a very negative bias and it fired on none of 1,000 random inputs. Leaky ReLU keeps a trickle of slope on the negative side precisely so a neuron can climb back out.

```text
  sigmoid           ReLU            leaky ReLU
  1 |   ____        |    /          |    /
    |  /            |   /           |   /
  0 |_/             |__/            |__/ (tiny slope on the left)
    +------         +------         +------
  flat both ends    flat on left    never fully flat
```

**The AlexNet story.** In 2012 Alex Krizhevsky, Ilya Sutskever and Geoffrey Hinton entered a large convolutional network (60 million parameters, five convolutional layers and three dense ones) in the ImageNet competition and won with a top-5 error rate of 15.3 percent against 26.2 percent for the runner-up. Their paper lists ReLU first among the design choices that cut training time. Their experiment compared a four-layer convolutional network on the CIFAR-10 image set, and the ReLU version reached 25 percent training error six times faster than an equivalent tanh network. They state that they could not have experimented with such large networks using the traditional saturating neurons. ReLU alone did not win the contest (the paper credits GPUs, dropout and other tricks too), but it made the experiment affordable.

**Inside today's language models.** The original transformer's feed-forward block used ReLU. Many later models switched to GELU, including BERT and GPT-3. LLaMA went a step further: its authors replaced ReLU with SwiGLU, following Noam Shazeer's 2020 paper, which reported that some gated variants improved quality over ReLU and GELU in transformer feed-forward layers. Because SwiGLU needs a second projection matrix, LLaMA shrinks the hidden width to two-thirds of the usual 4d to keep the parameter count comparable. The formula is *SwiGLU(x) = SiLU(xW) ⊗ (xV)*, where ⊗ means multiplying element by element: one projection decides how much of each feature to let through, the other supplies the feature. Which activation is best remains an empirical question, so treat any single ranking with suspicion.

```python
# Tested: values match the tables above
import numpy as np
from math import erf, sqrt
sig  = lambda z: 1 / (1 + np.exp(-z))
relu = lambda z: np.maximum(0, z)
gelu = lambda z: z * 0.5 * (1 + np.vectorize(erf)(z / sqrt(2)))
silu = lambda z: z * sig(z)

z = np.array([-2, 0, 2.0])
print(np.round(gelu(z), 3), np.round(silu(z), 3))   # [-0.046 0. 1.954] [-0.238 0. 1.762]

X = np.array([[0,0],[0,1],[1,0],[1,1]], float)
h1, h2 = relu(X.sum(1)), relu(X.sum(1) - 1)
print((h1 - 2 * h2).tolist())                        # [0.0, 1.0, 1.0, 0.0]  (XOR)
print(0.25 ** 10)                                    # 9.5e-07 (ten sigmoid layers, best case)
```

Three misconceptions are worth dropping now. Sigmoid is not obsolete: it remains the right output for a yes-or-no probability and the dial inside gates (the LSTM of 4.9 is built from them). Smoother is not automatically better, since ReLU still wins on simplicity and speed in many settings. And a network is never made more expressive by a "more nonlinear" activation alone; the combination of activation, depth and well-behaved training is what matters.

Smooth activations hand training a usable slope at every neuron, but nothing yet explains how those slopes get collected from the output all the way back to the first layer, which is the backpropagation algorithm of the next section.

---

## 4.3 Forward pass and backpropagation

### The vocabulary

The digit network from 4.1 has 101,770 parameters, and after one look at a training example its loss comes out as, say, 0.9. Every one of those parameters needs a verdict: raise it or lower it, and by how much? There is a brute-force way to get the verdicts. Nudge one weight by a tiny amount, rerun the whole network, and see how the loss changed. That reveals one weight's slope. Repeating it for every parameter costs 101,771 runs of the network for a single training step, and a language model with billions of parameters would need billions of runs per step. Nobody could train anything that way.

Backpropagation delivers every slope at once, for roughly the price of two extra runs. Getting there takes a handful of terms.

The **forward pass** is the ordinary run of the network: inputs go in, each layer computes its weighted sums and activations, and a prediction comes out, followed by the loss from 3.5. The values computed along the way (every weighted sum and every neuron output) are called **intermediate values**, and they get saved, or **cached**, because the second half of the algorithm needs them.

The whole calculation can be drawn as a **computational graph**: boxes for operations (multiply, add, ReLU, square) connected by arrows that carry values. The **gradient** of the loss with respect to some quantity is the answer to "if this number rose by a tiny amount, how much would the loss rise?". Weights with a large gradient matter a lot right now, and the sign says which way to push.

The tool that makes the computation tractable is the **chain rule**: if A affects B and B affects the loss, then A's effect on the loss is A's effect on B times B's effect on the loss. Each box therefore needs only two ingredients. Its **local gradient** is the box's own slope, how much its output moves per unit of its input. The **upstream gradient** is the gradient of the loss with respect to the box's output, handed back from the boxes that come later. Multiply them, and the product is the gradient for the box's input, which becomes the upstream gradient for the box before it.

The **backward pass**, or **backpropagation**, is that sweep: start at the loss, where the gradient of the loss with respect to itself is 1, and walk the graph in reverse, applying the multiplication at every box. One sweep leaves a gradient on every weight and bias in the network.

The most common confusion is between three different jobs, so a table is worth having:

| Job | What it does | Output |
|---|---|---|
| Forward pass | Runs inputs through the network | Prediction and loss |
| Backpropagation | Applies the chain rule backward | A gradient for every parameter |
| Optimizer step (gradient descent, 2.4) | Moves each parameter against its gradient | Updated weights |

Backpropagation only computes gradients; it never changes a weight. Gradient descent is the separate step that uses them. The general technique of computing derivatives by running a program and then sweeping back through it is called **reverse-mode automatic differentiation**, and backpropagation is its best-known special case. Frameworks like PyTorch automate it (4.7), but seeing it done by hand once is what makes everything later feel unmagical.

### At the whiteboard

**A toy network with real numbers.** Take the smallest network with a hidden layer: one input, one ReLU hidden neuron, one output. The input is *x* = 2 and the target is *y* = 1. The weights are *w1* = 0.5, *b1* = 0, *w2* = 3, *b2* = −1, and the loss is *(ŷ − y)²*.

```text
 FORWARD
 x=2 --[*w1=.5]--> z1=1 --[ReLU]--> a1=1
                                      |
 yhat=2 <--[*w2=3, +b2=-1]------------'
   |
 L = (yhat - 1)^2 = 1
```

The forward pass gives *z1* = 0.5 × 2 = 1, *a1* = ReLU(1) = 1, *ŷ* = 3 × 1 − 1 = 2, and a loss of (2 − 1)² = 1. Now sweep backward.

```text
 BACKWARD (gradient of L with respect to each value)
 dL/dyhat = 2
    |  x w2 (=3)
 dL/da1   = 6
    |  x ReLU slope (=1, because z1 > 0)
 dL/dz1   = 6
    |  x x (=2)           x w1 (=0.5)
 dL/dw1   = 12          dL/dx = 3
```

The first gradient, *dL/dŷ*, is the slope of the squared error: 2 × (2 − 1) = 2. Each box then takes the upstream value and multiplies by its own local slope, which is where the cache earns its keep. For a multiplication box, the gradient flowing to one input is the upstream value times the *other* input's forward value, so the forward values must be remembered. Addition simply copies the upstream gradient to both of its inputs. ReLU passes the gradient through where its input was positive and blocks it where the input was negative (this is exactly how a dead neuron from 4.2 stops learning).

| Parameter | Gradient | Where it came from |
|---|---|---|
| w2 | 2 | 2 × a1 (1) |
| b2 | 2 | 2 × 1 |
| w1 | 12 | 6 × x (2) |
| b1 | 6 | 6 × 1 |

To trust this, check it the slow way. Nudge *w1* up and down by a millionth, rerun the forward pass each time, and divide the change in loss by the size of the nudge. This **numerical gradient** came out at 12.0, and the other three matched too (6, 2 and 2). Now take one gradient descent step with a learning rate of 0.01: *w1* becomes 0.38, *b1* becomes −0.06, *w2* becomes 2.98 and *b2* becomes −1.02. A fresh forward pass gives a loss of 0.0044, down from 1. One round of backward-then-step did most of the work.

One more rule completes the picture. When a value feeds into more than one place, the gradients from each route add. For *y = x × x*, the variable *x* enters the multiplication twice, each route contributes *x*, and the total gradient is 2*x*, the familiar derivative.

**A realistic layer.** Real networks process a **batch**, a group of examples run together so the hardware stays busy. For a dense layer *Z = XW + b*, the backward pass is three matrix multiplications. Given the upstream gradient *dZ*, the weights' gradient is *Xᵀ · dZ*, the gradient passed to the previous layer is *dZ · Wᵀ*, and the bias gradient is *dZ* summed over the batch. Checked on a batch of 5 examples going from 3 inputs to 4 neurons, the shapes came out as (3, 4) for the weights, (5, 3) for the input and (4,) for the bias, matching the shapes of the things they correct.

At the output of a classifier, the starting gradient has a lovely form. For softmax followed by cross-entropy (3.4), the gradient with respect to the raw scores is simply the predicted probabilities minus the one-hot answer. With scores of 2.0, 1.0 and 0.1 and the first class correct, the probabilities are 0.659, 0.242 and 0.099, so the gradient is −0.341, 0.242 and 0.099: raise the correct score, lower the others in proportion to how much probability they stole. In the 784-128-10 network, this signal enters at the end, becomes the gradient for the 128-by-10 output weights, flows backward through the ReLU mask, and finally yields the gradient for all 784 × 128 first-layer weights.

How much does all this cost? Kaplan and colleagues, in their language-model scaling study, note that the backward pass takes about twice the compute of the forward pass, which is where the well-known rule of roughly six operations per parameter per training token comes from (two forward, four backward). So a training step costs about three forward passes, versus the 100,000-odd passes of the brute-force method. The memory bill is the other side of the deal: the backward pass needs the cached intermediate values from the forward pass, so training must hold on to them, and memory use grows with both depth and batch size. That is a large part of why training needs far more memory than serving the same model.

```python
# Tested: loss 1.385 -> 0.0628 (step 100) -> 0.0023 (step 2000);
# gradient check relative error about 5e-9
import numpy as np
sigmoid = lambda z: 1 / (1 + np.exp(-z))
X = np.array([[0,0],[0,1],[1,0],[1,1]], float)
Y = np.array([[0],[1],[1],[0.]])                    # XOR
rng = np.random.default_rng(3)
W1, b1 = rng.normal(size=(2, 4)), np.zeros(4)
W2, b2 = rng.normal(size=(4, 1)), np.zeros(1)

def forward(W1, b1, W2, b2):
    A1 = np.tanh(X @ W1 + b1)                       # hidden layer
    P = sigmoid(A1 @ W2 + b2)                       # output probability
    loss = -np.mean(Y * np.log(P) + (1 - Y) * np.log(1 - P))
    return A1, P, loss

def backward(W1, b1, W2, b2):
    A1, P, loss = forward(W1, b1, W2, b2)
    dZ2 = (P - Y) / len(X)                          # sigmoid + cross-entropy
    dW2, db2 = A1.T @ dZ2, dZ2.sum(0)
    dZ1 = (dZ2 @ W2.T) * (1 - A1 ** 2)              # through the tanh slope
    return X.T @ dZ1, dZ1.sum(0), dW2, db2, loss

for step in range(2001):
    dW1, db1, dW2, db2, loss = backward(W1, b1, W2, b2)
    W1 -= 0.5 * dW1; b1 -= 0.5 * db1                # the optimizer step
    W2 -= 0.5 * dW2; b2 -= 0.5 * db2

print(np.round(forward(W1, b1, W2, b2)[1].ravel(), 3))   # [0. 0.998 0.997 0.003]
```

This small program closes the loop opened in 4.1. A network with a hidden layer, which the perceptron rule could not train, now learns XOR by backpropagation. The predictions land near 0, 1, 1, 0.

### Where the idea came from, and what to watch for

The mathematics is older than its fame. The reverse-mode technique was described in a 1970 master's thesis by the Finnish mathematician Seppo Linnainmaa, without any reference to neural networks. Paul Werbos proposed applying it to neural networks in the 1970s but struggled to get it published, and related work by David Parker and Yann LeCun appeared in 1985. A survey of automatic differentiation notes that Rumelhart's group became aware of Parker's version only after their own discovery. What turned it into the standard method was a 1986 Nature paper by David Rumelhart, Geoffrey Hinton and Ronald Williams, "Learning representations by back-propagating errors", which showed hidden layers learning useful internal representations. That was the missing training method behind the XOR story of 4.1. Who deserves the credit is argued about to this day, and surveys of the field treat it as an idea rediscovered several times.

Four cautions follow from the mechanics. Backpropagation is not gradient descent; it feeds it. The thing flowing backward is a gradient, a slope, and not "the error" in some loose sense. Because the backward pass is a long chain of multiplications, the vanishing problem of 4.2 is built into it: if the typical factor along the chain is below one, early layers starve, and if it is above one, gradients explode instead. And a wrong gradient rarely crashes anything. The network just trains poorly and nobody knows why, which is why engineers compare a hand-written backward pass against a numerical gradient before trusting it, as was done above.

That chain of multiplications is also why the numbers the weights start with matter so much: set them badly and the product shrinks to nothing or blows up before learning begins, which is where the next section picks up.

---

## 4.4 Weight initialization

### The vocabulary

A 30-layer network is built, the data pipeline is checked twice, and training starts. The loss sits at its starting value and refuses to move, step after step. Nothing is broken. The trouble was baked in before the first update: by the time the very first example reached the last layer, its signal had been multiplied by one small factor after another until almost nothing was left, and the backward pass of 4.3 faced the same shrinking chain. Training did not fail. It never began.

The fix lives in **initialization**, the choice of starting values for the parameters. Weights need a start because gradient descent has to begin somewhere, and two separate things can go wrong with that start.

The first is **symmetry**. Suppose every weight begins at the same value, zeros included. Every neuron in a layer then computes exactly the same thing, receives exactly the same gradient, and is updated in exactly the same way, so the neurons stay clones of each other forever. A layer of 128 neurons behaves like a single neuron. Random starting values **break the symmetry**. Biases are a different story: starting them at zero is harmless, because the random weights already make the neurons differ.

The second is **scale**. Here a few terms help. A neuron's **fan-in** is the number of inputs feeding it, and the layer's **fan-out** is the number of neurons it feeds. **Variance** is the average squared distance of values from their mean, a measure of spread (Chapter 2.3.2), and the **standard deviation** is its square root. The **rms** (root mean square) of a set of values is their typical size regardless of sign. The question is how big the random starting weights should be, and the answer depends on the fan-in, as the next part shows.

Three named schemes cover most cases. Each draws weights at random with a variance chosen to keep the signal's size steady from layer to layer.

| Scheme | Weight variance | Built for |
|---|---|---|
| LeCun | 1 / fan-in | Roughly linear or tanh-like units |
| Xavier (Glorot) | 2 / (fan-in + fan-out) | Sigmoid and tanh |
| He (Kaiming) | 2 / fan-in | ReLU and its relatives |

The weights can be drawn from a bell curve (a **normal** or Gaussian distribution) or evenly from a range between −*a* and +*a* (a **uniform** distribution). The shape matters much less than the variance, and a uniform range of half-width *a* has variance *a²/3*, so the same variance is reached with a different formula. For Xavier, *a* = √(6 / (fan-in + fan-out)).

### At the whiteboard

**Symmetry, in one experiment.** Take the XOR network trained from scratch in 4.3, with four hidden neurons, and start every weight at 0.5 instead of at random values. After 2,000 training steps the four hidden neurons still have identical weights, the loss is stuck at 0.48, and the predictions for the four cases are 0.005, 0.665, 0.665 and 0.668. The network has collapsed into a single hidden neuron, which cannot compute XOR. With random starting weights, the same code reaches a loss of 0.0023 and predictions near 0, 1, 1 and 0.

**Scale, from one line of algebra.** A neuron computes *z = w₁x₁ + w₂x₂ + ... + wₙxₙ*. If the weights are random with mean zero and variance σ², and independent of the inputs, the variance of *z* is *n × σ² ×* (the average squared input). Each layer therefore multiplies the signal's variance by *n × σ²*. Set σ² = 1/*n* and that factor is exactly 1, which is the LeCun rule. For a tanh or linear unit that is the end of the story.

ReLU changes the arithmetic. It zeros every negative value, so about half of the squared signal disappears (I measured the ratio on random bell-curve data: 0.50). The factor per layer becomes *n × σ² / 2*, and the signal survives only if σ² = 2/*n*, which is the He rule.

```text
 each ReLU layer multiplies the signal's mean square by (n * var / 2)

   factor < 1   ->  shrinks layer after layer   (vanishing)
   factor = 1   ->  holds steady                (He: var = 2/n)
   factor > 1   ->  grows layer after layer     (exploding)
```

Here is the experiment behind that claim. A plain stack of ReLU layers, each 256 neurons wide, receives random input with rms 1.0, and the table shows the rms of the signal at the output.

| Starting weights | After 10 layers | After 30 layers |
|---|---|---|
| Tiny (std 0.01) | 3.5 × 10⁻¹⁰ | 4.8 × 10⁻²⁹ |
| Xavier (variance 1/n) | 0.031 | 0.000027 |
| PyTorch default (uniform, ±1/√n) | 0.00011 | 1.9 × 10⁻¹² |
| He (variance 2/n) | 0.76 | 0.64 |
| Big (std 0.2) | 3,565 | 1.1 × 10¹¹ |

Only He keeps the signal near its original size. Xavier fails here for exactly the reason the algebra predicts: each ReLU layer halves the mean square, and halving thirty times leaves a factor of 2⁻³⁰ in the mean square, or 2⁻¹⁵ ≈ 0.00003 in the rms, matching the table. The PyTorch default for linear layers draws from a uniform range of ±1/√fan-in, whose variance is 1/(3 × fan-in). That is six times smaller than He's, so every ReLU layer in a plain stack loses five-sixths of its mean square. Practitioners therefore either request He initialization explicitly for deep ReLU stacks or rely on the normalization layers of 4.5 and residual connections to keep signals healthy.

The backward pass obeys the same arithmetic. The gradient is multiplied by weights on the way down, with fan-out playing the role that fan-in plays going up. Xavier's formula averages the two, 2/(fan-in + fan-out), as a compromise between keeping the forward signal and the backward gradient steady. For layers where the two counts are equal the compromise is moot.

```python
# Tested: reproduces the 10-layer and 30-layer columns above (seed 0)
import numpy as np
rng = np.random.default_rng(0)
relu = lambda z: np.maximum(0, z)

def output_rms(depth, std, n=256, batch=1024):
    x = rng.normal(size=(batch, n))
    for _ in range(depth):
        x = relu(x @ (rng.normal(size=(n, n)) * std))
    return float(np.sqrt((x ** 2).mean()))

n = 256
print(output_rms(30, np.sqrt(1 / n)))   # Xavier: about 3e-05
print(output_rms(30, np.sqrt(2 / n)))   # He:     about 0.64
```

**The He et al. story.** In 2015, Kaiming He and colleagues at Microsoft Research derived the ReLU-aware rule above, pointing out that Xavier's derivation assumes linear units and so ignores what a rectifier does to the signal. Their test was a 30-layer convolutional network (27 convolutional and 3 dense layers). With He initialization it converged. With Xavier it stalled completely, and the authors watched the gradients diminish. The comparison deserves an honest reading, though. On a 22-layer model both schemes converged, with He's beginning to reduce the error a little earlier, and on a 14-layer model the accuracy of the two was essentially the same. And the 30-layer model that finally trained was less accurate than the 14-layer one (38.56 percent top-1 error against 33.82). Initialization made extreme depth trainable; it did not make depth pay off by itself. Residual connections, which return in 4.8, attacked that problem from another direction.

**Transformers.** In a transformer, each block adds its output into a running total called the residual stream (a **residual connection** simply adds a block's input back to its output, covered in Chapter 6.3). Those additions accumulate variance. The GPT-2 paper deals with this by scaling the weights of the residual layers at initialization by 1/√*N*, where *N* is the number of residual layers. A quick check shows why: the sum of 24 independent unit-variance contributions has rms 4.9, and dividing each by √24 brings the sum back to 1.0 (checked by code). BERT and ViT, for their part, draw weights from a normal distribution with standard deviation 0.02, truncated at two standard deviations so rare huge outliers are redrawn. These recipes look nothing like the textbook formulas, and they work because they obey the same principle: keep the signal the same size from the first layer to the last.

Three misconceptions to retire. "Random is random" is wrong, since scale is what matters and the shape of the distribution matters little. "Initialization only matters at the start" is half right: normalization layers and learning-rate warmup (a gentle ramp-up of the learning rate over the first steps, in the spirit of the schedules of Chapter 2.4.3) forgive a lot, but a poor start can still waste days of compute on a large run. And random initialization is not always the starting point: when a pretrained model is fine-tuned (Chapter 9), the starting weights are the pretrained ones, and a random start would throw away everything the model had learned.

A good start sets the signal's size correctly, yet training changes the weights at every step, and the signal can drift off course again. Rescaling the signal during training, rather than only at the beginning, is the job of the normalization layers in the next section.

---

## 4.5 Normalization (batch norm, layer norm)

### The vocabulary

A deep network can be made to train, but it is a fussy patient. The learning rate has to stay small, or the loss shoots off to infinity. The initialization has to be just right (4.4). Change either by a little, or add a layer, and the whole recipe may need retuning. Part of the reason is that every layer receives as input whatever the layers before it happen to produce, and those producers change at every update. A layer that learned to handle inputs centered around 5 may find them centered around 9 a hundred steps later.

**Normalization** fixes this by rescaling a layer's values, partway through the network, so they have a mean of 0 and a variance of 1. The recipe takes three steps: subtract the mean, divide by the standard deviation (the square root of the variance), and add a tiny constant **epsilon** (around 0.00001) inside the square root so that nothing divides by zero. Nothing about this is new for the numbers fed into a model, since standardizing input features is routine preprocessing. The twist is doing it inside the network, to the values flowing between layers.

Forcing every layer's values to mean 0 and variance 1 would also remove the network's freedom to use other scales when other scales are better. So each normalization layer ends with two learnable numbers per feature: a **scale** γ (gamma) and a **shift** β (beta), giving *output = γ × normalized + β*. They start at 1 and 0, so the layer begins as pure normalization, and training can undo it wherever that helps.

The real question is which values get grouped together when computing the mean and variance. Lay out a batch of data as a table, with one row per example and one column per feature:

```text
                 features ->
               f1    f2    f3    f4
 example 1  [   2     4     6     8  ]   <- LayerNorm: one row at a time
 example 2  [  10     0     0    10  ]

              ^
              BatchNorm: one column at a time (across the batch)
```

**Batch normalization** (BatchNorm) computes statistics down each column, so every feature is standardized across the examples in the current mini-batch (the group of examples processed together, 4.3). **Layer normalization** (LayerNorm) computes statistics along each row, so every example is standardized across its own features, with no reference to any other example. **RMSNorm** is a lighter variant of LayerNorm that skips subtracting the mean and just divides by the root mean square, the typical size of the values.

| | Normalizes over | Depends on the rest of the batch? | At inference | Typical home |
|---|---|---|---|---|
| BatchNorm | Each feature across the batch | Yes | Uses running averages saved during training | Convolutional vision models |
| LayerNorm | Each example across its features | No | Same computation as in training | Transformers |
| RMSNorm | Each example, no mean subtracted | No | Same computation as in training | Recent large language models |

One more term, since it frames the whole story. **Internal covariate shift** is the name Ioffe and Szegedy gave to the change in the distribution of a layer's inputs as earlier layers' weights change during training. Eliminating it was their stated motivation for BatchNorm. Whether that is really why it works turns out to be contested, as the story below explains.

### At the whiteboard

**The toy table.** Run the two-row table above through both layers (computed by code, γ = 1 and β = 0).

BatchNorm works down the columns. The first column holds 2 and 10, with mean 6 and variance 16, so it becomes −1 and +1. The other three columns land on +1/−1, +1/−1 and −1/+1 by the same arithmetic, giving rows of (−1, 1, 1, −1) and (1, −1, −1, 1). LayerNorm works along the rows. The first row (2, 4, 6, 8) has mean 5 and standard deviation 2.236, so it becomes (−1.342, −0.447, 0.447, 1.342). The second row (10, 0, 0, 10) has mean 5 and standard deviation 5, so it becomes (1, −1, −1, 1). RMSNorm on the first row divides by its root mean square of 5.477 and gives (0.365, 0.730, 1.095, 1.461), keeping the original shape without recentering it.

Two small observations pay off later. The BatchNorm output above looks suspiciously extreme, every value exactly ±1, and the reason is the batch of only two examples: with so few rows, the column statistics say almost nothing. And epsilon earns its keep when a feature is constant across the batch. Feed three identical values into BatchNorm and the variance is zero, but thanks to epsilon the result is a clean 0, 0, 0 instead of a division by zero.

**What it does inside a deep stack.** Reuse the 30-layer ReLU experiment from 4.4, with LayerNorm applied to each layer's weighted sums before the ReLU. Without normalization, the output rms depends brutally on the starting weights: 3 × 10⁻¹² with a PyTorch-default-style start, 0.87 with He, 4 × 10¹⁰ with a std of 0.2, and 7 × 10⁻²⁹ with a std of 0.01. With LayerNorm in every layer, all four land in the same place, between 0.68 and 0.70, which is the rms of a ReLU applied to unit-variance values. The signal's size no longer depends on how the weights began. Normalization does not replace a sensible initialization, since the weights' directions still matter, but it forgives the scale mistakes that would otherwise kill a run.

```text
 without normalization        with normalization after each layer
 layer 1  -> signal x0.1      layer 1  -> rescaled to ~1
 layer 2  -> signal x0.1      layer 2  -> rescaled to ~1
 ...                          ...
 layer 30 -> ~0               layer 30 -> rescaled to ~1
```

**Why BatchNorm has a weak spot.** Each column's mean is estimated from the batch, and the estimate gets noisier as the batch shrinks. For a feature with unit variance, the batch mean wobbles with a standard deviation of 1/√*B*, which I confirmed by simulation: 0.71 at batch size 2, 0.35 at 8, 0.18 at 32 and 0.06 at 256. At small batch sizes the "normalization" injects substantial random noise. There is a second wrinkle: at inference time a single input may arrive alone, so BatchNorm cannot use batch statistics. It uses **running averages**, smoothed means and variances collected during training, and the model therefore behaves differently in training and at inference. Forgetting to switch modes is a classic source of puzzling accuracy drops, and 4.7 shows where that switch lives in PyTorch.

```python
# Tested: values match the toy table above
import numpy as np
eps = 1e-5

def batch_norm(X, gamma=1.0, beta=0.0):     # standardize each column
    return gamma * (X - X.mean(0)) / np.sqrt(X.var(0) + eps) + beta

def layer_norm(X, gamma=1.0, beta=0.0):     # standardize each row
    mu, var = X.mean(1, keepdims=True), X.var(1, keepdims=True)
    return gamma * (X - mu) / np.sqrt(var + eps) + beta

def rms_norm(X, g=1.0):                     # no mean subtraction
    return g * X / np.sqrt((X ** 2).mean(1, keepdims=True) + eps)

X = np.array([[2, 4, 6, 8], [10, 0, 0, 10]], float)
print(np.round(layer_norm(X), 3))   # [[-1.342 -0.447 0.447 1.342] [1. -1. -1. 1.]]
print(np.round(batch_norm(X), 3))   # [[-1. 1. 1. -1.] [1. -1. -1. 1.]]
```

**The BatchNorm story.** In 2015, Sergey Ioffe and Christian Szegedy at Google reported that adding BatchNorm to a top ImageNet classifier let it match the original model's accuracy with 14 times fewer training steps (about 7 percent of them) and then exceed it. Their paper also credits BatchNorm with allowing much higher learning rates, making the network less sensitive to initialization, and in some cases removing the need for dropout (4.6). An ensemble of batch-normalized networks reached 4.82 percent top-5 test error, below the 5.1 percent error attributed to human raters.

Three years later, Shibani Santurkar and colleagues at MIT asked whether the paper's explanation was right. They found that the link between BatchNorm's benefit and reduced internal covariate shift was tenuous at best, and that BatchNorm might not even reduce it in a meaningful sense. Their alternative: it makes the optimization landscape smoother, so gradients are more predictable and larger steps are safe. The technique works, which nobody disputes, and the reason it works is still discussed.

**Why transformers use LayerNorm.** BatchNorm fits convolutional image models comfortably, but language models give it four problems. Sequences vary in length and are padded, so batch statistics would mix real tokens with padding. Batches are often small per device, which makes the statistics noisy. At generation time the model produces one token at a time, so the "batch" at inference can be a single position. And mixing information across different examples in a batch is something nobody wants in a language model. LayerNorm, which looks only at one token's own features, avoids all four, and RMSNorm trims the cost a little further by skipping the mean. The LLaMA models (4.2) use RMSNorm.

Where the normalization sits matters too. The original transformer normalized after each sublayer's residual addition (**Post-LN**). Xiong and colleagues proved in 2020 that, at initialization, this makes the gradients near the output large, which is why such models needed a careful learning-rate warm-up. Normalizing inside the residual branch instead (**Pre-LN**) gives well-behaved gradients at initialization, and they showed Pre-LN transformers could train without warm-up. Modern large models mostly use Pre-LN, normalizing the input of each sublayer instead of its output, and a 2025 study notes that open models have begun experimenting with a third placement that normalizes both sides and that there is still no consensus on the best layout.

```text
 Post-LN (original)           Pre-LN (common in LLMs)
   x                            x
   |-----------.                |-----------.
   v           |                v           |
 [sublayer]    |              [Norm]        |
   v           |                v           |
   + <---------'              [sublayer]    |
   v                            v           |
 [Norm]                         + <---------'
   v                            v
  out                          out
```

Four misconceptions to clear away. Normalization is not just input preprocessing; it happens at layers throughout the network and its statistics change as training moves the weights. BatchNorm does not behave the same in training and at inference. LayerNorm is not simply "better" than BatchNorm: it suits sequence models, while BatchNorm remains common in convolutional vision networks. And normalization does not make initialization irrelevant, it forgives the scale of the starting weights, not all of their problems.

Ioffe and Szegedy's remark that BatchNorm can reduce the need for dropout points at the next topic, because normalization quietly regularizes as a side effect, while dropout is a regularizer built on purpose.

---

## 4.6 Dropout

### The vocabulary

A team trains a wide network on a modest dataset. Training accuracy reaches 99 percent; validation accuracy stalls at 85. The gap is overfitting (3.6), and a weight penalty (3.7) closes only some of it. Looking inside the network, the team finds the likely cause: some units have stopped learning anything useful alone. Unit A has learned to fix the specific mistakes unit B makes on the training examples, and B has learned to count on A to clean up after it. Together they fit the training set beautifully. Apart, or on new data where B's mistakes look different, they are worthless. This tangle of units that only work in each other's company is called **co-adaptation**, and it is a quiet form of memorization.

**Dropout** attacks it directly. On every training step, each hidden unit's output is forced to zero with some probability *p*, chosen independently and freshly each time. The probability *p* is the **drop probability** (its complement, 1 − *p*, is the keep probability). The 0-or-1 pattern drawn for a step is the **mask**. A unit that might vanish on any step cannot count on a partner being present, so it has to learn something that helps no matter which other units are around.

Dropout has a neat second reading. Every random mask selects a different smaller network from the full one, and the networks all share the same weights. A layer of *n* units has 2ⁿ possible masks (a mere 4 units give 16 sub-networks; a layer of 4,000 gives a number too large to write out). Training with dropout is, loosely, training a huge **ensemble**, a group of models whose predictions are combined, without paying for separate models. The original authors made exactly that point, and described the test-time network as an approximate average of all the thinned ones.

Training and inference then need different behavior, and this is where beginners trip. With a drop probability of 0.5, a unit's downstream neighbours see about half as much total input during training as they will at inference, when nothing is dropped. The classic fix, from the 2012 paper, was to halve the outgoing weights at test time. Modern code uses the mirror image, called **inverted dropout**: during training, scale the surviving outputs up by 1/(1 − *p*), so their expected value matches the original, and at inference simply run the full network with no mask and no scaling.

| Layer | During training | At inference |
|---|---|---|
| Dropout | Random mask, survivors scaled by 1/(1 − p) | Does nothing |
| BatchNorm (4.5) | Statistics from the current batch | Running averages saved from training |
| LayerNorm (4.5) | Statistics from each example | Same computation |

Dropout is not the same as L2 or weight decay (3.7): those shrink the weights and leave every unit present, while dropout leaves the weights alone and removes units at random. A cousin called DropConnect, proposed in 2013, drops individual weights instead of whole units.

### At the whiteboard

**The toy case.** Take four activations, (2, 4, 6, 8), and *p* = 0.5. One possible mask is (1, 0, 1, 0). The survivors are doubled and the rest zeroed, giving (4, 0, 12, 0). Another step draws a different mask. Averaged over 100,000 random masks, the output comes out as (2.00, 3.99, 5.97, 8.00), the original vector to within sampling noise, which is the point of the scaling. Without it, the summed signal would average 10 during training against 20 at inference, a 2× mismatch.

```text
  step 1               step 2               inference
  [o] [X] [o] [X]      [X] [o] [o] [o]      [o] [o] [o] [o]
   |       |            |   |   |            |   |   |   |
   '--next layer--'     '--next layer--'     '--next layer--'

  random mask each step                      all units, no mask,
  (X = dropped)                              no extra scaling
```

The backward pass (4.3) treats the mask exactly like the ReLU mask of 4.2. A dropped unit contributed nothing to the forward pass, so no gradient reaches it on that step, and its incoming weights stay untouched. Surviving units get their gradient multiplied by the same scaling factor.

```python
# Tested: expectation check from the text
import numpy as np
rng = np.random.default_rng(0)
a, p = np.array([2., 4., 6., 8.]), 0.5

def dropout(a, p):                           # inverted dropout
    mask = rng.random(a.shape) >= p          # keep with probability 1 - p
    return a * mask / (1 - p)

avg = np.mean([dropout(a, p) for _ in range(100_000)], axis=0)
print(np.round(avg, 2))                      # about [2. 4. 6. 8.]
# In a training step the same mask multiplies the backward gradient,
# so a dropped unit gets zero gradient. At inference: no mask, no scaling.
```

**A realistic setting.** In AlexNet (4.2), dropout with *p* = 0.5 was applied to the first two fully connected layers, the huge ones near the end. The authors reported substantial overfitting without it, and that dropout roughly doubled the number of iterations needed to converge. That trade is typical: dropout buys better generalization at the cost of slower, noisier training. Input layers normally get a much lower drop rate than hidden layers, since discarding raw input information is far more destructive than silencing one of many hidden units.

Dropout's popularity peaked in the era of big networks and small datasets, and its place has shifted since. The original work used *p* = 0.5, and the rates used in practice have fallen steadily as datasets have grown. BERT, GPT-2 and T5 all used 0.1, and the LLaMA paper reports no use of dropout. A 2025 study from Stanford ran single-epoch pretraining experiments (BERT-base and Pythia models of 160 million and 1.4 billion parameters) and found that removing dropout entirely gave the most capable models across their measures, so the authors advocate dropping it for pretraining where every example is seen once. The logic is the 3.6 diagnosis in action: when each example is seen only once, there is little chance to memorize, and a regularizer that adds noise only gets in the way. A different 2023 paper took the opposite view of the same trend and proposed "early dropout", used only at the start of training, to help models that underfit. Dropout's job, it seems, depends on whether the problem is overfitting or underfitting.

**An experiment that did not go the textbook way.** To see dropout on a small scale, I trained a one-hidden-layer network (100 tanh units) on just 12 noisy points from a sine wave, for 30,000 steps, and compared drop probabilities of 0, 0.2 and 0.5. Each row averages 8 random starts, and validation error is measured on 500 fresh points (the noise floor is about 0.2).

| Drop probability | Training RMSE | Validation RMSE | Gap |
|---|---|---|---|
| 0 | 0.111 | 0.277 | 0.166 |
| 0.2 | 0.227 | 0.356 | 0.129 |
| 0.5 | 0.306 | 0.434 | 0.128 |

Dropout narrowed the gap between training and validation error exactly as advertised, and yet validation error got worse, because the noise raised training error faster than it reduced memorization. Shrinking the gap is not the goal; the validation number is. A second configuration (300 units) was a near tie at *p* = 0.2 (0.295 against 0.293) and worse at 0.5. A tiny regression problem is not the setting dropout was designed for, since the 2012 gains came on large networks for speech, digit and object recognition. The lesson is to treat dropout as a tool for a specific diagnosis, the high-variance row of the table in 3.6, and to check validation error before and after. The drop probability is a hyperparameter like any other and should be tuned on the validation set.

**Dropout after training.** One research thread keeps dropout switched on at inference time and runs the same input through the network many times. The spread of the answers serves as a rough measure of the model's uncertainty (often called Monte Carlo dropout, from Gal and Ghahramani in 2016). That is a deliberate exception to the usual rule.

Three misconceptions are worth clearing away. Dropout does not delete units permanently; every unit is back at inference, and each trained model contains the full network. It also does not belong in the evaluation path: forgetting to switch a model into inference mode leaves random masks active during testing, so the same input gives different answers each time, a bug that 4.7 shows how to avoid. And "more dropout is safer" is false, as the table above shows. Too much simply underfits.

Everything so far has been written out by hand, with the forward pass, the backward pass, the optimizer step and the mode switches all spelled out in NumPy, and the next section shows how PyTorch automates nearly all of it.

---

## 4.7 PyTorch: tensors, autograd, `nn.Module`, training loop

### The vocabulary

Back in 4.3, backpropagating through a two-layer network took about twenty lines of hand-derived formulas. Add a convolution, a layer norm and a dropout step, and every one of those needs its own backward formula, written by hand, with the matrix shapes lined up by hand, and with one sign error away from a network that trains "a bit" and nobody can say why. NumPy also runs only on the processor, while real training needs graphics processors (GPUs), which are thousands of small arithmetic units working in parallel. The work needs to be automated, and **PyTorch** is one of the most widely used frameworks for doing it, in research and in production.

PyTorch's building blocks line up neatly with everything built by hand in 4.1 to 4.6.

A **tensor** is PyTorch's multi-dimensional array, a cousin of the NumPy array with two extra abilities: it can live on a GPU, and it can remember how it was computed. Three attributes describe one. Its **shape** is the size along each axis (a batch of 64 images of 28 by 28 pixels has shape 64 × 1 × 28 × 28). Its **dtype** is the number format, usually 32-bit floating point (float32) for weights and 64-bit integers (int64) for class labels. Its **device** says where it lives, the processor or a particular GPU, and tensors can only be combined when they share a device.

**Autograd** is PyTorch's automatic differentiation engine, the reverse-mode idea from 4.3 packaged as a library. When a tensor is created with `requires_grad=True`, PyTorch records every operation applied to it as the code runs. Calling `.backward()` on the final loss replays that record in reverse and deposits the gradients in each tensor's `.grad` attribute. Because the record is built while the code executes, it is called a **define-by-run** (or dynamic) graph. The older style, **define-and-run**, fixes the whole graph before any data flows through it, and was used by Theano and by early TensorFlow.

An **`nn.Module`** is the base class for any layer or whole network. It bundles the parameters (weights and biases, held as `nn.Parameter` tensors that autograd tracks automatically) with a `forward` method that says how inputs become outputs. Modules nest: a network is a module holding layer modules, and `model.parameters()` collects every weight in the tree at once. `nn.Linear` is a dense layer, `nn.ReLU` the activation, `nn.Sequential` chains modules in order, and `nn.Dropout` and `nn.LayerNorm` are the dropout and normalization layers of 4.5 and 4.6.

An **optimizer** (`torch.optim.SGD`, `Adam`, `AdamW`) holds the parameters and, on `.step()`, applies the update rule using whatever sits in each `.grad`. A **`DataLoader`** feeds the training data in shuffled batches. Finally, a model has two modes. `model.train()` is for training and `model.eval()` is for evaluation and deployment, and the switch changes how dropout and batch normalization behave (the table in 4.6 listed exactly how).

| Written by hand in 4.1 to 4.6 | PyTorch equivalent |
|---|---|
| NumPy arrays | `torch.Tensor`, on CPU or GPU |
| A hand-derived `backward` function | `loss.backward()` |
| Variables `W1, b1, W2, b2` | Parameters inside `nn.Linear` modules |
| `W -= lr * dW` | `optimizer.step()` |
| Dropout mask code | `nn.Dropout`, which turns itself off in eval mode |
| Normalization functions | `nn.BatchNorm1d`, `nn.LayerNorm` |
| He initialization | `torch.nn.init.kaiming_normal_` |

### At the whiteboard

**How autograd works, in code you can run.** The best way to understand the engine is to build a miniature one. The class below stores a number, remembers which values it was computed from, and knows how to push gradients back to them. It is the 4.3 algorithm, with each operation recording its own backward rule as it runs.

```python
# Tested: reproduces the 4.3 toy example (gradients 12, 6, 2, 2 and dx = 3)
class Value:
    def __init__(self, data, parents=(), backward_fn=None):
        self.data, self.grad = float(data), 0.0
        self._parents, self._backward_fn = parents, backward_fn

    def __add__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other.data, (self, other))
        def back():
            self.grad += out.grad; other.grad += out.grad
        out._backward_fn = back
        return out

    def __mul__(self, other):
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other))
        def back():
            self.grad += out.grad * other.data     # uses cached forward values
            other.grad += out.grad * self.data
        out._backward_fn = back
        return out

    def relu(self):
        out = Value(max(0.0, self.data), (self,))
        def back(): self.grad += out.grad * (1.0 if self.data > 0 else 0.0)
        out._backward_fn = back
        return out

    def __sub__(self, other): return self + (other * -1)

    def backward(self):
        order, seen = [], set()
        def visit(v):                       # parents before children
            if id(v) not in seen:
                seen.add(id(v))
                for p in v._parents: visit(p)
                order.append(v)
        visit(self)
        self.grad = 1.0                     # the loss's gradient with respect to itself
        for v in reversed(order):           # sweep from the loss back to the inputs
            if v._backward_fn: v._backward_fn()

x = Value(2.0)
w1, b1, w2, b2 = Value(0.5), Value(0.0), Value(3.0), Value(-1.0)
yhat = w2 * (w1 * x + b1).relu() + b2
L = (yhat - 1.0) * (yhat - 1.0)
L.backward()
print(w1.grad, b1.grad, w2.grad, b2.grad, x.grad)   # 12.0 6.0 2.0 2.0 3.0
```

The numbers are those of 4.3. Two details deserve attention. Every `back()` uses `+=`, because a value that feeds several places must collect gradients from all of them: for *y = x × x* the code gives 6.0 at *x* = 3, the familiar 2*x*. And that same `+=` means gradients **accumulate**. Calling `backward()` twice without clearing the gradients doubled the result to 12.0 in my test. PyTorch behaves the same way, which is why the training loop below clears the gradients on every step.

```text
 x  --\
      (*) -> (+b1) -> (relu) -> (*w2)
 w1 --/                            |
                                  (+b2) -> (-1) -> (square) -> L

 forward : every operation is recorded as it runs
 backward: replay the record in reverse; each step adds into .grad
```

**The same toy in PyTorch.**

```python
# Untested: PyTorch is not installed in my sandbox. The expected output
# is the NumPy-verified result from 4.3 and the Value class above.
import torch

x  = torch.tensor(2.0)
w1 = torch.tensor(0.5,  requires_grad=True)
b1 = torch.tensor(0.0,  requires_grad=True)
w2 = torch.tensor(3.0,  requires_grad=True)
b2 = torch.tensor(-1.0, requires_grad=True)

yhat = w2 * torch.relu(w1 * x + b1) + b2
loss = (yhat - 1.0) ** 2
loss.backward()
print(w1.grad, b1.grad, w2.grad, b2.grad)   # tensor(12.) tensor(6.) tensor(2.) tensor(2.)
```

**A realistic training loop.** Here is the digit network from 4.1 (784 inputs, 128 hidden units, 10 outputs) with the pieces from 4.2 to 4.6 added: He initialization, dropout, a weight-decay optimizer and a validation pass.

```python
# Untested (PyTorch not installed here); checked line by line against the
# scenarios discussed below. x_train: float32 (N,1,28,28); y_train: int64 (N,)
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

device = "cuda" if torch.cuda.is_available() else "cpu"

model = nn.Sequential(
    nn.Flatten(),                        # 28x28 image -> 784 numbers
    nn.Linear(784, 128), nn.ReLU(), nn.Dropout(0.2),
    nn.Linear(128, 10),                  # raw scores (logits): no softmax here
).to(device)
nn.init.kaiming_normal_(model[1].weight, nonlinearity="relu")   # He init (4.4)
nn.init.zeros_(model[1].bias)

loss_fn   = nn.CrossEntropyLoss()        # softmax + cross-entropy in one step
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)
train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=64, shuffle=True)
val_loader   = DataLoader(TensorDataset(x_val,   y_val),   batch_size=256)

for epoch in range(5):
    model.train()                        # dropout on
    for xb, yb in train_loader:
        xb, yb = xb.to(device), yb.to(device)
        loss = loss_fn(model(xb), yb)    # forward pass and loss
        optimizer.zero_grad()            # clear gradients left from the last step
        loss.backward()                  # backpropagation (4.3)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)   # optional
        optimizer.step()                 # the weight update

    model.eval()                         # dropout off
    correct = 0
    with torch.no_grad():                # no graph recording needed
        for xb, yb in val_loader:
            xb, yb = xb.to(device), yb.to(device)
            correct += (model(xb).argmax(dim=1) == yb).sum().item()
    print(epoch, loss.item(), correct / len(x_val))
```

Every line of the loop corresponds to something earlier in the chapter. The order inside the training step is the one to memorize: forward pass, clear old gradients, backward pass, update. The optional clipping line rescales the gradients if their combined size exceeds a threshold (here 1.0), a guard against the exploding gradients of 4.4 that LLaMA's training recipe also uses.

Most beginner bugs in a loop like this announce themselves through a recognizable symptom, so it helps to have the symptoms in one place.

| Symptom | Likely cause | Fix |
|---|---|---|
| Loss behaves erratically, updates seem to be too large | `zero_grad()` forgotten, so gradients pile up across batches (the `+=` seen above) | Call it every step |
| Validation results wobble, or the same input gives different answers | `model.eval()` forgotten, so dropout is still active and batch norm still uses batch statistics | Switch to eval mode before evaluating |
| Memory climbs during validation | `torch.no_grad()` missing, so autograd keeps recording | Wrap evaluation in it |
| Training looks odd with `CrossEntropyLoss` | A softmax was added before the loss, so it is applied twice | Feed raw logits |
| Error about devices | Model on the GPU, data on the CPU (or the reverse) | Move both with `.to(device)` |
| Error about the label type | Labels are floats instead of int64 | Convert with `.long()` |

Gradient accumulation can also be used on purpose. Running several small batches and calling `optimizer.step()` only after the last one simulates a larger batch than memory allows, because the gradients have been summed in the meantime.

**Why define-by-run won.** The two styles of framework differ in when the graph exists. In the define-and-run style of Theano and early TensorFlow, a researcher builds the graph, then runs data through it, so an error surfaces far from the line that caused it. Chainer, first released in June 2015, was an early champion of define-by-run, where the graph is created as ordinary code executes, so a researcher can print, step through and debug it like any Python program. PyTorch emerged from Facebook AI Research in 2016 as a reimplementation of ideas from the older Torch library and was released publicly in January 2017. Its tape-based autograd made the dynamic style the default for research, and TensorFlow later added its own eager execution mode. In September 2022 the project moved from Meta to the PyTorch Foundation under the Linux Foundation.

Dynamic graphs have a cost in speed, since the framework cannot see the whole computation in advance. PyTorch 2.0 answered with `torch.compile`, which captures the code and generates optimized kernels while the model is still written as ordinary Python. The 2.10 release in January 2026 lists performance work and numerical-debugging tools, deprecates TorchScript in favour of `torch.export`, and notes that releases now arrive roughly every two months, so the details here will date. Check the current documentation for anything version-specific.

Four misconceptions to clear away. A tensor is not just a NumPy array, since it carries a device and a gradient history. Autograd is neither symbolic algebra nor numerical nudging; it is the reverse sweep over a recorded list of operations. `loss.backward()` does not change a single weight, which the optimizer step does. And a model should be called as `model(x)` rather than `model.forward(x)`, because the first form runs PyTorch's bookkeeping hooks along with the computation.

The loop above is the skeleton every later model in this book hangs on, and the next section swaps its dense layers for convolutions, the layers that made image recognition work.

---

## 4.8 Convolutional neural networks

### The vocabulary

Feed an ordinary 224 × 224 color photo to the multilayer perceptron of 4.1. The photo holds 224 × 224 × 3 = 150,528 numbers, so a first hidden layer of just 1,000 neurons would need 150,529,000 parameters (weights plus biases) before the network has done anything clever. That is the smaller of two problems. The larger one is that a dense layer treats the pixels as an unordered list. A cat two pixels to the left produces a completely different input vector, so the network would have to learn "cat" separately for every possible position, and it has no idea that pixel 5 and pixel 6 are neighbours.

Images have structure that a dense layer ignores. Nearby pixels belong together, and the same pattern (an edge, an eye) means the same thing wherever it appears. A **convolutional neural network**, or CNN, is a network built to exploit exactly those two facts.

Its central object is the **filter** (also called a **kernel**): a small grid of weights, say 3 × 3. The filter is placed over a patch of the image, each weight is multiplied by the pixel beneath it, and the products are summed and a bias added, which is the dot product of Chapter 2.1.2. That single number is one output. Slide the filter across the whole image, one position at a time, and the outputs form a grid called a **feature map**, which records how strongly the pattern the filter looks for appears at each location. The step between positions is the **stride**, and **padding** adds a border of zeros around the image so the filter can also be centered on edge pixels. (Strictly speaking, deep-learning libraries compute a cross-correlation, which is the same sliding operation without flipping the kernel, and still call it convolution.)

Two design choices are what make this cheap and effective. **Local connectivity** means each output depends only on a small patch of the input, not on every pixel. **Weight sharing** means the same filter, with the same weights, is used at every position. The patch of the original image that can influence one value in a layer is that value's **receptive field**, and it grows as layers are stacked.

A real layer holds many filters, each producing its own feature map, and the maps are stacked into **channels**. The input photo has three channels (red, green, blue), and a convolutional layer with 64 filters outputs 64 channels. **Pooling** shrinks each feature map by summarizing small blocks, keeping the largest value (**max pooling**) or the average (**average pooling**). Finally the maps are flattened into one long vector and handed to dense layers, the **classifier head**, which produce the class scores.

One pair of terms is easy to confuse. A layer is **translation equivariant** if shifting the input shifts the output by the same amount. It is **translation invariant** if shifting the input does not change the output at all. Convolution gives the first. Pooling, and eventually the final dense layers, give the network a degree of the second.

| | Dense layer | Convolutional layer |
|---|---|---|
| Each output sees | Every input | A small local patch |
| Weights | A separate set per output | One small filter reused everywhere |
| Knows about neighbours | No | Yes |
| Parameters for a 224 × 224 × 3 input | Millions per output neuron | 27 per 3 × 3 filter (plus a bias) |

### At the whiteboard

**A filter on a tiny image.** Take a 6 × 6 image whose left three columns are 0 (dark) and right three columns are 9 (bright), and slide the 3 × 3 filter with rows of (−1, 0, 1) over it. Where the patch is flat the filter gives 0, and where the patch straddles the dark-to-bright boundary it gives 27 (three rows, each contributing 9). The output is a 4 × 4 feature map, and the size follows a formula: *output size = floor((n − k + 2p) / s) + 1*, with image size *n*, filter size *k*, padding *p* and stride *s*. Here (6 − 3 + 0) / 1 + 1 = 4.

```text
 image (6x6)            filter (3x3)       feature map (4x4)
 0 0 0 9 9 9            -1  0  1            0 27 27  0
 0 0 0 9 9 9            -1  0  1            0 27 27  0
 0 0 0 9 9 9            -1  0  1            0 27 27  0
 0 0 0 9 9 9   conv->                       0 27 27  0
 0 0 0 9 9 9
 0 0 0 9 9 9            columns 1-2 light up: the edge is there
```

Move the edge one column to the left, so the bright region starts at column 2, and the feature map's bright band moves one column left as well, giving rows of (27, 27, 0, 0). That is translation equivariance, observed directly. The filter here was written by hand for illustration; in a trained CNN the filter values are learned by backpropagation like any other weights.

**Pooling.** Max pooling with a 2 × 2 window and stride 2 turns the 4 × 4 map with rows (1,3,2,0), (4,2,1,1), (0,1,5,2), (2,2,3,1) into the 2 × 2 map with rows (4, 2) and (2, 5). Each output keeps the strongest response in its block. A small shift of the pattern inside a block often leaves the output unchanged, which is where pooling's partial invariance comes from.

**The parameter bill.** The dense first layer from the opening needs 150,529,000 parameters. A convolutional layer with 64 filters of size 3 × 3 over three channels needs 64 × (3 × 3 × 3) + 64 = 1,792, roughly 84,000 times fewer, because the same few weights are reused at every position. The first layer of a ResNet-style network (a 7 × 7 filter, three input channels, 64 filters, stride 2, padding 3) has 9,472 parameters and turns a 224 × 224 image into a 112 × 112 map per filter.

Stacking also grows the receptive field cheaply. Each extra 3 × 3 layer at stride 1 widens the view by two pixels, so one layer sees 3 × 3, two see 5 × 5, three see 7 × 7. With 64 channels in and out, three 3 × 3 layers cost 110,592 weights against 200,704 for a single 7 × 7 layer that sees the same region, and they also put two extra activation functions in between, which adds expressive power. Small stacked filters became a standard design pattern for exactly this reason.

**How the backward pass handles shared weights.** One filter weight is used at every position, so it feeds many outputs, and the fan-out rule from 4.3 applies: its gradient is the sum of the contributions from all positions. I checked this on a 5 × 5 image with a 3 × 3 filter, summing each position's contribution by hand and comparing against a numerical gradient. The two agreed to within 7 × 10⁻⁹. Frameworks do the same thing automatically.

**A small CNN for digits.** Here is a network for 28 × 28 grayscale digits, with the shape and parameter count after each layer (computed by code).

| Layer | Parameters | Output shape (channels × height × width) |
|---|---|---|
| Conv 1 → 16 filters, 3 × 3, padding 1 | 160 | 16 × 28 × 28 |
| Max pool 2 × 2 | 0 | 16 × 14 × 14 |
| Conv 16 → 32 filters, 3 × 3, padding 1 | 4,640 | 32 × 14 × 14 |
| Max pool 2 × 2 | 0 | 32 × 7 × 7 |
| Flatten | 0 | 1,568 |
| Dense 1,568 → 10 | 15,690 | 10 |

The total is 20,490 parameters, about a fifth of the 101,770 in the dense network of 4.1, and it uses the spatial structure instead of discarding it. Notice that most of the parameters now sit in the last dense layer. Many modern networks replace that layer with **global average pooling**, which averages each feature map down to a single number, shrinking the head further.

```python
# Untested (PyTorch is not installed in my sandbox). The shapes and the
# parameter total of 20,490 come from the arithmetic checked above.
import torch
from torch import nn

cnn = nn.Sequential(
    nn.Conv2d(1, 16, kernel_size=3, padding=1), nn.ReLU(),   # -> 16 x 28 x 28
    nn.MaxPool2d(2),                                         # -> 16 x 14 x 14
    nn.Conv2d(16, 32, kernel_size=3, padding=1), nn.ReLU(),  # -> 32 x 14 x 14
    nn.MaxPool2d(2),                                         # -> 32 x 7 x 7
    nn.Flatten(),                                            # -> 1568
    nn.Linear(32 * 7 * 7, 10),                               # -> 10 class scores
)
x = torch.randn(64, 1, 28, 28)       # (batch, channels, height, width)
print(cnn(x).shape)                  # expected: torch.Size([64, 10])
```

The training loop is exactly the one from 4.7. Only the model changed.

### What the layers learn, and three stories

A deep CNN builds its understanding in layers. Early layers respond to simple patterns such as edges and colour blobs, later ones to textures and parts, and the last ones to whole objects. The ResNet authors describe deep networks as naturally integrating low-, mid- and high-level features in this way, and the depth of the stack is what lets the levels be enriched.

**LeNet.** In 1989 Yann LeCun and colleagues at Bell Labs combined convolutional layers with backpropagation to read handwritten zip codes. The mature version, LeNet-5, was described in a 1998 paper by LeCun, Bottou, Bengio and Haffner. That paper reports a check-reading system built around LeNet-5 that was deployed commercially in NCR's check-recognition systems and was reading millions of checks in banks across the United States.

**AlexNet.** In 2012, as 4.2 described, a deep CNN with five convolutional and three dense layers, ReLU activations, dropout and GPU training won the ImageNet contest with a top-5 error of 15.3 percent against 26.2 percent for the runner-up. The margin was large enough that the result is widely treated as a turning point for vision.

**ResNet.** By 2015 the obvious next step was to stack more layers, and the obvious step failed. Kaiming He and colleagues documented a **degradation problem**: past a certain depth, adding layers to a plain network made accuracy saturate and then fall, and the cause was not overfitting, because the deeper network had higher *training* error too. On CIFAR-10, a 56-layer plain network trained worse than a 20-layer one. That should be impossible in principle, since the extra layers could simply copy their input and match the shallower network, but gradient descent was not finding that solution. The authors noted that normalized initialization (4.4) and normalization layers (4.5) had already made networks of tens of layers able to converge, so something else was in the way.

Their fix was the **residual connection**. Instead of asking a block of layers to learn a desired mapping *H(x)* directly, let it learn the difference *F(x) = H(x) − x* and output *F(x) + x*, where the "+ x" is a shortcut that skips the block. If the best thing a block can do is nothing, it is far easier to push *F* toward zero than to make a stack of nonlinear layers reproduce the identity. The shortcut adds no parameters and almost no computation. It also gives gradients a direct path backward: the derivative of *F(x) + x* is *F′(x) + 1*, and that "+ 1" never vanishes. As a scalar toy, a 50-layer chain where each layer multiplies the gradient by 0.9 leaves a factor of 0.005, while 50 residual blocks with a small branch slope of 0.01 give (1.01)⁵⁰ ≈ 1.6. The real picture is more complicated, but the intuition holds.

The results were decisive. The authors' 152-layer residual network was eight times deeper than VGG nets yet had lower complexity, and an ensemble of such networks reached 3.57 percent top-5 error and won the ILSVRC 2015 classification competition, along with first place in detection, localization and segmentation tasks. Residual connections have since spread far beyond vision. Every transformer block you will meet in Chapter 6.3 wraps its sublayers in the same "+ x" shortcut, which is also the reason the Pre-LN and Post-LN placements of 4.5 have a "residual stream" to argue about.

Four misconceptions are worth dropping. A CNN is not invariant to shifts by construction, only equivariant, and it handles rotation and scale changes poorly unless the training data includes them. "Convolution" in these libraries does not flip the kernel. CNNs are not images-only: the same idea works on one-dimensional signals such as audio or time series. And pooling is not mandatory, since many modern designs downsample with strided convolutions instead. Vision transformers (Chapter 16.1) now compete with CNNs on many image tasks, but the ideas here, local patterns, shared weights and skip connections, keep turning up inside them.

A CNN assumes its input is a grid, which suits an image, but a sentence or an audio stream is a sequence of unpredictable length where order is the whole point, and that calls for a network with memory, the subject of the next section.

---

## 4.9 RNN, LSTM, GRU

### The vocabulary

A voicemail arrives, three seconds or three minutes long, and a system has to turn it into text. The input has no fixed size, which already rules out the dense networks of 4.1, whose input layer must have a set number of slots. A CNN (4.8) copes with size by sliding a window, but a window of 5 frames cannot connect a word at the start of a sentence to a verb at the end. And order is everything: "dog bites man" and "man bites dog" contain the same words. What the problem needs is a network that reads the input one piece at a time and carries a memory forward.

A **sequence** is an ordered list of items: words in a sentence, audio frames, daily stock prices. Each position is a **time step**, whether or not it has anything to do with a clock. A **recurrent neural network** (RNN) processes a sequence one step at a time with a single small network, applied over and over with the same weights. After each step it hands a vector called the **hidden state** to itself for the next step, and that vector is its entire memory: a fixed-size summary of everything seen so far. The update at step *t* is

*hₜ = tanh(W_h · hₜ₋₁ + W_x · xₜ + b)*

so the new state depends on the previous state and the current input. Drawing the loop as a chain of copies, one per time step, is called **unrolling**. Reusing the same weights at every step is the sequence analogue of the weight sharing in a CNN: the filter slides across space there, and here the same cell slides across time. Training uses backpropagation on the unrolled chain, called **backpropagation through time**.

```text
   x1        x2        x3
   |         |         |
   v         v         v
 [ RNN ]-->[ RNN ]-->[ RNN ]--> ...    (same weights in every box)
   |  h1     |  h2     |  h3
   v         v         v
  y1        y2        y3
```

The trouble starts with that chain. The gradient of 4.3 now travels backward through every time step, multiplied by the same recurrent weights again and again. If the multiplier is below 1 the signal from early steps fades away (**vanishing gradients**), and if it is above 1 the signal grows without bound (**exploding gradients**). The result is that a plain RNN learns short-range patterns and has real trouble connecting events many steps apart, a **long-range dependency**. Exploding gradients are handled by gradient clipping (4.7). Vanishing ones need a change of design.

The **LSTM** (long short-term memory) is that change. The name is an oxymoron that makes sense once explained: it is a short-term memory (the hidden state) engineered to last a long time. It adds a second vector, the **cell state** *c*, a lane running through time that information can ride along untouched, and it controls that lane with three **gates**. A gate is a vector of numbers between 0 and 1, produced by a sigmoid (4.2), that multiplies another vector element by element: 0 blocks, 1 lets everything through, and in-between values let some through. The **forget gate** *f* decides how much of the old cell state to keep, the **input gate** *i* how much of the new candidate content *g* to write, and the **output gate** *o* how much of the cell to expose as the hidden state:

*cₜ = f ⊙ cₜ₋₁ + i ⊙ g,  hₜ = o ⊙ tanh(cₜ)*

where ⊙ means element-by-element multiplication. The **GRU** (gated recurrent unit) is a leaner design with two gates, an update gate *z* and a reset gate, and no separate cell state. Its core is a blend: *hₜ = (1 − z) ⊙ hₜ₋₁ + z ⊙ h̃ₜ*, where *h̃ₜ* is the candidate new state.

| | Vanilla RNN | LSTM | GRU |
|---|---|---|---|
| State carried forward | h | h and c | h |
| Gates | None | Forget, input, output | Update, reset |
| Parameters for input size d, hidden size h | h(h + d) + h | 4 × that | 3 × that |
| Main idea | Reuse one cell over time | Protected memory lane | LSTM-like, with fewer parts |

### At the whiteboard

**A tiny RNN forgetting.** Use a single number as the state: *hₜ = tanh(0.5 × hₜ₋₁ + xₜ)*, and feed the input sequence (1, 0, 0). The first step gives *h₁* = tanh(1) = 0.762. With no further input, *h₂* = tanh(0.5 × 0.762) = 0.363 and *h₃* = 0.180. The memory of that first input roughly halves every step. After 20 steps the state is 1.4 × 10⁻⁶: gone. And the gradient of the final state with respect to the first one, the quantity backpropagation through time needs, is 1.6 × 10⁻⁶ at that point, so the network cannot learn that step 1 mattered.

It is worth being careful about what makes gradients explode. In this scalar example with a recurrent weight of 1.5, I expected an explosion and got the opposite: the gradient over 20 steps was 3 × 10⁻⁸, because the state saturates near 0.86 where the tanh slope is small. Explosions need the linear regime, which a vector-valued network can reach in some directions. A plain linear recurrence shows the arithmetic cleanly: if each step multiplies the signal by 0.9, fifty steps leave 0.005; by 1.0, exactly 1; by 1.1, 117. The knife edge at 1.0 is why training plain RNNs is so touchy.

**The LSTM's protected lane.** Take hand-picked gate values: forget 0.8, input 0.6, output 0.9, candidate content 0.5, and an old cell state of 2.0. The new cell state is 0.8 × 2.0 + 0.6 × 0.5 = 1.9, and the hidden state is 0.9 × tanh(1.9) = 0.861. The gate arithmetic is the whole mechanism.

```text
 c_prev --[x f]--(+)------------------> c
                  ^                       \
          [x i] --'                        tanh --[x o]--> h
            ^
     g = tanh(W [h_prev, x] + b)
     f, i, o = sigmoid(W [h_prev, x] + b)     each between 0 and 1
```

The point is what the cell state does to gradients. The path from *cₜ₋₁* to *cₜ* has no weight matrix and no squashing function on it, only an element-wise multiplication by the forget gate and an addition. Information, and the gradient that follows it backward, passes through unchanged wherever the forget gate is near 1. The original LSTM paper called this lane the **constant error carousel**. Compare how a gradient survives along each path:

```text
 gradient back through time:
   plain RNN:   x(w * tanh slope)  at every step    -> shrinks fast
   LSTM cell:   x f                at every step    -> stays near 1
                                                        if f is near 1
```

A forget gate of 0.5 leaves 10⁻⁶ after 20 steps, 0.9 leaves 0.12, and 0.99 leaves 0.82 (and 0.61 after 50). The network learns to hold its gates near 1 for information worth keeping. Practitioners noticed that this is easier if training starts that way: Jozefowicz and colleagues found that adding a bias of 1 to the forget gate closed the gap between the LSTM and the GRU. A bias of 1 gives an initial gate of sigmoid(1) = 0.73, which on its own is not enough to carry a signal far (0.73²⁰ is 0.002), so the network still has to learn to push it higher.

The GRU's blend works the same way in a different shape. With an update gate of 0.2, a previous state of 1.0 and a candidate of −1.0, the new state is 0.8 × 1.0 + 0.2 × (−1.0) = 0.6, a gentle move toward the candidate. With *z* near 0 the old state is simply copied forward, which is the GRU's version of the protected lane.

**Counting parameters.** With an input of size 100 and a hidden state of 128, a vanilla RNN has 128 × (128 + 100) + 128 = 29,312 parameters, a GRU three times that (87,936) and an LSTM four times (117,248). The LSTM pays for four sets of weights, one each for the three gates and the candidate. (PyTorch keeps two bias vectors per gate rather than one, so its LSTM count comes to 117,760.)

```python
# Tested: the NumPy cell runs a 30-step sequence; the gate arithmetic above
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))
d, h = 100, 128
rng = np.random.default_rng(0)

def lstm_step(x, h_prev, c_prev, W, b):
    z = W @ np.concatenate([h_prev, x]) + b
    f, i, o, g = np.split(z, 4)                 # four blocks of h numbers each
    f, i, o, g = sig(f), sig(i), sig(o), np.tanh(g)
    c = f * c_prev + i * g                      # forget some, write some
    return o * np.tanh(c), c                    # new hidden state, new cell state

W = rng.normal(size=(4 * h, h + d)) * 0.05
b = np.zeros(4 * h); b[:h] = 1.0                # forget-gate bias of 1
h_t, c_t = np.zeros(h), np.zeros(h)
for _ in range(30):
    h_t, c_t = lstm_step(rng.normal(size=d), h_t, c_t, W, b)
print(h_t.shape, c_t.shape)                     # (128,) (128,)
```

**A realistic setup.** For classifying a sentence, each word is first turned into a vector by an embedding layer (4.11 and Chapter 5.3), the vectors are fed one by one to an LSTM, and the final hidden state goes through a dense layer to produce class scores.

```python
# Untested (PyTorch is not installed in my sandbox); shapes follow the
# nn.LSTM documentation: input (batch, seq_len, features) when batch_first=True
import torch
from torch import nn

class SentenceClassifier(nn.Module):
    def __init__(self, vocab_size, emb_dim=100, hidden=128, classes=2):
        super().__init__()
        self.emb  = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.lstm = nn.LSTM(emb_dim, hidden, batch_first=True)
        self.head = nn.Linear(hidden, classes)

    def forward(self, tokens):                  # tokens: (batch, seq_len), int64
        _, (h_n, _) = self.lstm(self.emb(tokens))
        return self.head(h_n[-1])               # last layer's final state -> scores
```

A practical wrinkle: sentences in a batch have different lengths, so shorter ones are padded with a dummy token. Reading the final state after the padding would be reading the memory of nothing, so real code either packs the sequences (PyTorch has a utility for this) or picks the state at each sentence's true last position.

**The industry story.** For about three decades, the standard way to turn speech into text relied on Gaussian mixture models for the acoustics. Google Voice transcription, launched in 2009, used them. In 2015 Google's team rebuilt it around LSTM networks, and according to their own write-up the recognition error rate dropped to roughly half what it had been with the original system. The ideas behind that rebuild had a long history: Hochreiter had analyzed the vanishing-gradient problem in a 1991 thesis, he and Schmidhuber had published the LSTM in 1997, and Gers and colleagues had added the forget gate around 1999 and 2000 after noticing that cells without a way to reset could grow indefinitely. The GRU came in 2014 from Cho and colleagues as a simplification, and a careful comparison by Chung and colleagues found its performance comparable to the LSTM's. A later search over more than ten thousand RNN architectures found some that beat both on certain tasks but not on all.

The limits of recurrence explain what comes next. The state is a fixed-size summary, so a long input must be squeezed into the same few hundred numbers. And since step *t* cannot start until step *t* − 1 finishes, the work cannot be spread across the time steps in parallel, which makes training on GPUs slow compared with a CNN or a transformer. Attention (Chapter 6.1) attacks the first limit, and the transformer removes the second.

Four misconceptions to clear away. The hidden state does not remember everything; it remembers what the network learned to keep, compressed. LSTMs mitigate vanishing gradients without abolishing them, and exploding gradients still need clipping. Gates are not on-off switches but smooth values between 0 and 1, which is what lets gradient descent train them. And recurrence is not dead as an idea: it returns in the state-space models of Chapter 7.5.

Everything so far maps one input to one output, a label for an image or a class for a sentence. Translating a sentence needs an input sequence turned into an output sequence of a different length, and that pairing of two recurrent networks is the next section.

---

## 4.10 Sequence-to-sequence models

### The vocabulary

Translate "I love you" into French and the answer is "je t'aime": three words in, two words out. Translate the English "I have seen him" into German and the verb lands at the very end of the sentence ("Ich habe ihn gesehen"). The network of 4.9 produced one output per input step, so output *t* could depend only on the words up to *t*. Translation breaks that arrangement three ways: the output length differs from the input length, the word order differs, and the first word of the output may depend on the last word of the input. A translator reads the whole sentence first and then writes. The network has to do the same.

A **sequence-to-sequence** model (often shortened to seq2seq) maps an input sequence to an output sequence whose length is not fixed in advance. It is built from two recurrent networks. The **encoder** reads the entire input, one step at a time, and compresses it into a single vector, the **context vector**, which is simply its final hidden state (4.9). The **decoder** is a second network that starts from that vector and writes the output one token at a time.

Generation needs two special **tokens** (the units a sequence is chopped into, usually words or word pieces, Chapter 5.1). A start token, written `<sos>`, tells the decoder to begin. An end token, written `<eos>`, is something the decoder itself learns to emit when the sentence is finished, which is how the output length gets decided at run time. Generation is **autoregressive**, meaning each output token is predicted from the tokens already produced, and the model's total probability for an output follows the chain rule of Chapter 2.3.3:

*P(y₁ … y_T′ | x) = P(y₁ | x) × P(y₂ | y₁, x) × ... × P(y_T′ | y₁ … y_T′₋₁, x)*

```text
 source:  I     love    you         target:  <sos>   je   t'aime
          |      |       |                     |      |      |
        [enc]--[enc]--[enc]--context vector-->[dec]--[dec]--[dec]
                                                |      |      |
                                                v      v      v
                                               je   t'aime  <eos>
```

Training raises a question: what should the decoder be fed at each step? **Teacher forcing** answers it: during training, feed the decoder the correct previous target token, whatever the model itself would have predicted. The decoder's inputs are the target sequence shifted right by one position, starting with `<sos>`, and its labels are the target sequence ending with `<eos>`. At inference there is no correct answer to feed it, so the decoder must consume its own previous predictions. The mismatch between the two regimes is called **exposure bias**: the decoder was never trained on its own mistakes.

| | During training | At inference |
|---|---|---|
| Decoder input at step t | The correct previous target token | The model's own previous output |
| Loss | Cross-entropy at every step (3.4, 3.5) | Not computed |
| Stops when | The target ends | The model emits `<eos>` |

Choosing each output token also takes a rule. **Greedy decoding** takes the single most probable token at every step. **Beam search** keeps the *k* best partial outputs at each step instead (*k* is the beam width) and expands all of them, at the cost of more work. Chapter 10.1 covers decoding in depth. Translation quality is scored with **BLEU**, a number from 0 to 100 that measures how many short word sequences in the machine's translation also appear in human reference translations, where higher is better.

### At the whiteboard

**The toy case, with the shifting made explicit.** For the target "je t'aime", the training data is the following (checked by code): the decoder's inputs are `<sos>`, `je`, `t'aime`, and its labels are `je`, `t'aime`, `<eos>`. At step 1 it sees only the start token and must say "je", at step 2 it sees "je" and must say "t'aime", and at step 3 it sees "t'aime" and must say "end". The loss is the sum of the three cross-entropy terms. Because the decoder starts from the encoder's context vector, the gradient from those losses flows back through the decoder, through the context vector and into the encoder, so the two networks are trained together with the backpropagation of 4.3 and the through-time version of 4.9.

**Why choosing greedily can fail.** Suppose the first word can be A (probability 0.6) or B (0.4). After A, the second word is X or Y at 0.5 each. After B, it is X with probability 0.9 and Y with 0.1. Greedy decoding picks A, then X, for a whole-sequence probability of 0.6 × 0.5 = 0.30. The best sequence is B then X, at 0.4 × 0.9 = 0.36. A beam of width 2 keeps both A and B after the first step, expands both, and finds 0.36. Locally best choices do not guarantee a globally best output. A related effect makes errors compound: a decoder that is right 95 percent of the time per token produces a flawless 20-token output only 36 percent of the time (0.95²⁰), and a flawless 50-token output only 8 percent of the time.

**The bottleneck.** Everything the decoder will ever know about the source sentence has to fit in one fixed-size vector. A context vector of 512 numbers has about 100 numbers per word for a 5-word sentence and about 10 for a 50-word one. That cannot be a comfortable fit. The fix that made seq2seq practical is attention, introduced for translation by Bahdanau and colleagues in 2014 and studied in depth in Chapter 6.1. Instead of relying on the last encoder state alone, the decoder looks back at all the encoder's states at every step and takes a weighted mix of them. Here is a miniature version with dot-product scores (Bahdanau's original scored with a small learned network, but the idea is the same). Take three encoder states (1, 0), (0, 1) and (1, 1), and a decoder query of (1, 0). The scores are 1, 0 and 1, the softmax turns them into weights of 0.422, 0.155 and 0.422, and the weighted mix is (0.845, 0.578), a context vector built fresh for this decoding step and leaning toward the source positions that match the query.

```python
# Untested (PyTorch is not installed in my sandbox). Shapes follow the
# nn.GRU and cross_entropy documentation: GRU hidden state is (layers, batch, hid).
import torch
from torch import nn

class Encoder(nn.Module):
    def __init__(self, vocab, emb=256, hid=512):
        super().__init__()
        self.emb = nn.Embedding(vocab, emb, padding_idx=0)
        self.rnn = nn.GRU(emb, hid, batch_first=True)
    def forward(self, src):                       # src: (batch, src_len)
        _, h = self.rnn(self.emb(src))
        return h                                  # the context vector: (1, batch, hid)

class Decoder(nn.Module):
    def __init__(self, vocab, emb=256, hid=512):
        super().__init__()
        self.emb = nn.Embedding(vocab, emb, padding_idx=0)
        self.rnn = nn.GRU(emb, hid, batch_first=True)
        self.out = nn.Linear(hid, vocab)
    def forward(self, tokens, h):                 # tokens: (batch, steps)
        y, h = self.rnn(self.emb(tokens), h)      # start from the encoder's state
        return self.out(y), h                     # logits: (batch, steps, vocab)

# Training step with teacher forcing; tgt = <sos> w1 w2 ... <eos>, padded with 0
logits, _ = dec(tgt[:, :-1], enc(src))            # inputs: everything but the last token
loss = nn.functional.cross_entropy(
    logits.reshape(-1, V_tgt), tgt[:, 1:].reshape(-1), ignore_index=0)  # labels: shifted left

# Greedy generation (use model.eval() and torch.no_grad() around this)
def translate(src, max_len=50, sos=1, eos=2):
    h = enc(src)
    tok = torch.full((src.size(0), 1), sos)
    out = []
    for _ in range(max_len):
        logits, h = dec(tok, h)
        tok = logits[:, -1].argmax(-1, keepdim=True)   # most probable next token
        out.append(tok)
        if (tok == eos).all(): break
    return torch.cat(out, dim=1)
```

The training step and the generation loop use the same decoder in two different ways, which is the teacher-forcing table above in code.

### Two stories: a reversed sentence, and Google Translate

**Sutskever, Vinyals and Le (2014).** The paper that gave the approach its name used four-layer LSTMs for both encoder and decoder to translate English to French. Its most memorable detail is a trick: the source sentence is fed to the encoder in reverse order, while the target keeps its normal order. For a single LSTM, reversing the source lifted the BLEU score on the English-to-French test set from 26.17 to 30.59. The authors' explanation is that reversal places the first source words next to the first target words in processing time, creating many short-range dependencies that make the optimization easier. They also say plainly that they do not have a complete explanation for how large the gain was. An ensemble of five reversed LSTMs with beam search reached 34.81 BLEU, ahead of the phrase-based statistical system's 33.30 on the same test set. Rescoring that system's candidate translations with the LSTM reached 36.5, close to the best published result of 37.0. The authors also reported no real degradation on sentences below 35 words, a result for their reversed-source model, not for fixed-vector models in general. The closest predecessor, Cho and colleagues' RNN encoder-decoder, had mainly been used to score phrase pairs inside a statistical translation system, whereas Sutskever's team generated translations directly.

**Google Neural Machine Translation (2016).** Two years later Google reported GNMT, a production translation system that is a seq2seq model grown up. It used 8 LSTM layers in the encoder and 8 in the decoder, with residual connections between layers (4.8) to help gradients flow and an attention connection from the decoder to the encoder. To keep training parallel, the attention connected the bottom decoder layer to the top encoder layer. It split words into sub-word units called wordpieces, so rare words could be handled, and used low-precision arithmetic on Google's custom chips to speed up inference. Its beam search used a length-normalization and a coverage penalty, which encourages output that covers all the words of the source sentence. In a human side-by-side evaluation on a set of isolated simple sentences, GNMT cut translation errors by an average of 60 percent compared with Google's phrase-based production system, and the authors report the same size of improvement on several language pairs, including English with French, Spanish and Chinese.

One more detail from that paper is a lesson from 3.8. The team tried to optimize BLEU directly using reinforcement learning, but they found that the improvement in the BLEU score did not show up in human evaluation. A metric is a proxy for what people care about, and a model can climb the proxy without improving the real thing.

Four misconceptions are worth clearing away. The context vector is not "the meaning" of the sentence; it is a compressed state that the decoder happens to be able to use, and it degrades as sentences grow, as the bottleneck arithmetic suggests. Teacher forcing is a training convenience and does not describe how the model behaves when deployed. A higher BLEU score does not guarantee better translations for a reader, as the GNMT team found. And the encoder-decoder pattern is not specific to translation or to recurrent networks: swap in a CNN (4.8) as the encoder and an RNN decoder and the same recipe can write captions for images, and swap both for transformers (Chapter 6.6) and it becomes the encoder-decoder transformer used in many modern translation systems.

All of these systems compress or re-read words, but a word has so far been a plain number to the network, an index into a vocabulary with no sense of meaning. How words get turned into useful vectors in the first place is the last topic of the chapter.

---

## 4.11 Word embeddings (word2vec, GloVe)

### The vocabulary

Every sequence model in 4.9 and 4.10 started by turning each word into something numeric, and the plainest way to do that has two problems. Give each of the 50,000 words in a vocabulary its own slot, and a word becomes a 50,000-long vector with a single 1 and 49,999 zeros, a **one-hot vector**. That is huge and almost entirely empty. Worse, every pair of different words is exactly equally unrelated: the dot product of any two distinct one-hot vectors is 0, so "cat" is as far from "dog" as it is from "carburetor". Whatever the network learns about "cat" tells it nothing about "dog", and each word has to be learned from scratch.

An **embedding** replaces that with a short, dense vector of real numbers, typically a few hundred, in which position in the space carries meaning. Words used in similar ways land near each other, and "near" is measured with the cosine similarity of Chapter 2.1.4. The vectors for all words are stored in an **embedding matrix** with one row per vocabulary word, so using an embedding is just looking up a row. Here is a toy in two dimensions: with cat = (0.9, 0.8), dog = (0.7, 0.9) and car = (−0.7, 0.6), the cosine similarity of cat and dog comes out at 0.98, and of cat and car at −0.14.

Where would such vectors come from? From the **distributional hypothesis**, the observation that words used in similar contexts tend to have similar meanings. "Cat" and "dog" both appear near "fed", "chased" and "pet"; "cat" and "carburetor" do not. A **context window** is the stretch of words within a fixed distance (say two positions) on either side of a word, and the embeddings are trained to reflect which words show up in each other's windows.

**word2vec**, published by Tomas Mikolov and colleagues at Google in 2013, is the method that made this practical. It comes in two variants. **Skip-gram** takes a word and predicts the words in its window. **CBOW** (continuous bag of words) does the reverse, predicting the middle word from the words around it. Both are shallow, with a single layer of weights and no hidden layers, in the sense of 4.1. Predicting a word from the full vocabulary would need a softmax over 50,000 outputs at every step, so word2vec uses **negative sampling**: for each real (word, neighbour) pair, train the model to give a high score, and for a handful of randomly chosen fake neighbours, to give a low score. A hard multi-class problem becomes a few cheap yes-or-no ones. A second trick, **subsampling**, randomly skips very frequent words such as "the", whose company tells the model very little.

**GloVe** (Global Vectors), from Pennington, Socher and Manning at Stanford in 2014, takes a different route to a similar place. It first counts, across the whole corpus, how often each pair of words co-occurs, and then fits vectors so that the dot product of two words' vectors matches the logarithm of their co-occurrence count. The GloVe authors argued that methods like skip-gram train on separate local windows and so make poor use of the corpus-wide statistics, while their weighted least-squares fit uses those counts directly.

| | One-hot | word2vec | GloVe |
|---|---|---|---|
| Vector | 50,000 numbers, one 1 | A few hundred dense numbers | A few hundred dense numbers |
| Learned from | Nothing | Predicting neighbours in local windows | Fitting global co-occurrence counts |
| Similar words are close | No (all distances equal) | Yes | Yes |
| Kind of training | None | Gradient descent on a prediction task | Weighted least squares on counts |

### At the whiteboard

**An embedding is a lookup, and a lookup is a matrix product.** Multiplying a one-hot vector by the embedding matrix picks out exactly one row. I confirmed in code that the lookup and the product give identical results. So the first layer of any text model is an ordinary weight matrix, trained by the same backpropagation as every other weight, and its size is the vocabulary times the embedding width: 50,000 × 300 is 15 million parameters (the `nn.Embedding` layer in the 4.9 and 4.10 code).

**Making training pairs.** For the sentence "the cat sat on the mat" and a window of 2, skip-gram creates 18 (center word, neighbour) pairs. The word "sat" contributes four: (sat, the), (sat, cat), (sat, on), (sat, the). Training pushes the vector of the center word and the vector of each real neighbour to have a large dot product, and pushes it away from *k* randomly drawn words. For one pair with center vector *v* and neighbour vector *u′*, the objective that is maximized is *log σ(u′ · v) + Σ log σ(−uᵢ′ · v)*, with the sum over the *k* fake neighbours and σ the sigmoid of 4.2. The first term wants the real pair to score high and the second wants each fake pair to score low.

**A miniature word2vec.** I built a 20-word corpus from two topics (animals chasing and eating, vehicles driving and needing fuel), generated 3,000 sentences from 14 templates, and trained skip-gram with negative sampling in NumPy: 16-dimensional vectors, a window of 2, five negative samples per pair, five passes over the data. The learned cosine similarities:

| Pair | Cosine similarity |
|---|---|
| car, truck | 0.995 |
| cat, dog | 0.68 |
| dog, truck | 0.196 |
| cat, car | 0.181 |

Words from the same topic ended up close and words from different topics far apart, from nothing but which words appear near which.

```python
# Tested: this training loop produced the table above (seed 0)
import numpy as np
sig = lambda z: 1 / (1 + np.exp(-z))

def train_pair(Win, Wout, c, o, negs, lr=0.05):
    """One skip-gram update: center word c, real neighbour o, fake neighbours negs."""
    vc = Win[c].copy()
    g = sig(Wout[o] @ vc) - 1                  # real pair: push the score up
    grad_c = g * Wout[o]
    Wout[o] -= lr * g * vc
    for n in negs:                             # fake pairs: push the score down
        g = sig(Wout[n] @ vc)
        grad_c += g * Wout[n]
        Wout[n] -= lr * g * vc
    Win[c] -= lr * grad_c                      # the center word's vector is the embedding
```

**The idea behind GloVe.** Count co-occurrences in the same corpus and compare how often a word appears near "cat" versus near "car". The word "chased" accounted for 17 percent of the distance-weighted contexts around "cat" and for none around "car". "Drove" showed the opposite pattern, 0 near "cat" and 11 percent near "car". The word "the" sat at 50.3 percent for "cat" and 50.2 percent for "car", a ratio of 1.00. Ratios of co-occurrence probabilities are informative where the words differ and flat where they don't, and that is the signal GloVe's objective is built to reproduce. I also fitted the GloVe objective on this tiny corpus, and it was too weak to be a demonstration: after centering the vectors, "cat" and "dog" came out at a cosine of 0.91 and "cat" and "car" at 0.86, a much smaller gap than skip-gram's. Twenty words and a few thousand sentences do not give GloVe the statistics it needs, which is a fair reminder that these methods were built for corpora of billions of words.

**The famous arithmetic.** Mikolov, Yih and Zweig showed earlier in 2013 that vector arithmetic on such embeddings captures relationships: the vector for "king" minus "man" plus "woman" lands closest to "queen". The word2vec paper then set out to maximize how well these vector operations work. A two-dimensional toy shows the mechanics. Let one axis be gender (male +1, female −1) and the other royalty (royal 1, ordinary 0), so man = (1, 0), woman = (−1, 0), king = (1, 1) and queen = (−1, 1). Then king − man + woman = (−1, 1), whose nearest neighbour is queen (cosine 1.0, against 0.56 for "girl" and −0.24 for "prince" in this toy). Real vectors are not this tidy, and the query words themselves are excluded when searching for the nearest neighbour.

**The production picture.** word2vec's appeal was speed. Its skip-gram model avoids dense matrix multiplications entirely, and the authors reported that an optimized single-machine implementation could train on more than 100 billion words in one day. They also found that subsampling the frequent words speeds training by a factor of 2 to 10 and improves the vectors of rarer words. Embeddings like these were widely used as the first layer for text tasks such as document ranking, sentiment analysis and question retrieval, trained once on a huge corpus and then reused, which saved every downstream project from learning what "cat" means.

### What the vectors absorb, and where they stop

Embeddings learn from text, so they learn what the text contains. In 2016, Bolukbasi and colleagues showed that word embeddings trained on Google News articles carried gender stereotypes to a disturbing degree. The same arithmetic that correctly answers "man is to king as woman is to queen" also answered "man is to computer programmer as woman is to homemaker" and "father is to doctor as mother is to nurse". They proposed an algorithm that reduces the gender direction in an embedding while preserving its ability to solve ordinary analogies. This is the Amazon recruiting lesson of 3.1 in a new setting: a model reproduces the associations in its training data, including the ones nobody wants.

Mikolov and colleagues acknowledged the limits of these word-level vectors themselves: they are indifferent to word order and cannot represent idiomatic phrases from the individual words alone, which led them to extend the method to learn vectors for whole phrases. Other limits follow from the design. Each word gets exactly one vector, so "bank" (river or money) is a single point despite its two meanings. Words never seen in training have no vector at all, which is why the sub-word units of 4.10 and Chapter 5.1 matter. Contextual embeddings, where the vector for a word depends on the sentence around it, arrived with models such as BERT (Chapter 7.1). And in a modern language model, the embedding table is the same lookup described here, but it is no longer trained separately in advance. It is the first layer, learned together with everything else by backpropagation (Chapter 5.3).

Four misconceptions to clear away. The individual dimensions of an embedding do not have labels like "animal" or "gender"; the meaning lives in directions and distances across the whole vector. "King − man + woman = queen" is a cherry-picked success rather than a law: it holds approximately, for some relations and not others, and only once the query words are excluded. word2vec is not deep learning in the sense of this chapter, since each model is a single layer of weights. And an embedding is not universal: vectors trained on news text, on medical records and on another language, or from a different decade, will place the same word in different neighbourhoods.

**Takeaway.** Deep learning, as this chapter built it, is simple units stacked in layers and trained by gradient descent: a bend in each unit so layers do not collapse (activations), a backward sweep that prices every weight (backpropagation), care that signals neither die nor explode (initialization and normalization), a check on memorization (dropout), a framework that automates the bookkeeping (PyTorch), architectures that exploit the structure of the data (convolution for grids, recurrence and encoder-decoders for sequences), and a way to turn symbols into vectors (embeddings). Everything in Part II, from tokenization to attention to the largest language models, is assembled from these parts, so the next stop is Chapter 5, where the raw text itself gets cut into the pieces that these embeddings will represent.

---

## Sources

### Sources for 4.1

1. Cornell Chronicle. "Professor's perceptron paved the way for AI, 60 years too soon." https://psychology.cornell.edu/news/professors-perceptron-paved-way-ai-60-years-too-soon (Cornell University; covers the 1958 Navy announcement, the Mark I Perceptron, and the 1969 *Perceptrons* book)
2. "Perceptron." Wikipedia. https://en.wikipedia.org/wiki/Perceptron (Mark I hardware; Minsky and Papert already knew multilayer networks could compute XOR)
3. Cybenko, G. "Approximation by Superpositions of a Sigmoidal Function." Mathematics of Control, Signals, and Systems 2, 303-314 (1989).
4. Chong, K. F. E. "A closer look at the approximation capabilities of neural networks." ICLR 2020. https://arxiv.org/abs/2002.06505 (history of the universal approximation theorem, including Hornik 1991, and the caveat that the number of hidden units can be arbitrarily large)

### Sources for 4.2

1. Krizhevsky, A., Sutskever, I., and Hinton, G. "ImageNet Classification with Deep Convolutional Neural Networks." NeurIPS 2012. https://papers.nips.cc/paper/4824-imagenet-classification-with-deep-convolutional-neural-networks (ReLU versus tanh training speed on CIFAR-10; ILSVRC-2012 result)
2. Shazeer, N. "GLU Variants Improve Transformer." 2020. https://arxiv.org/abs/2002.05202 (ReLU in the original feed-forward block; GELU, Swish and gated variants)
3. Touvron, H., et al. "LLaMA: Open and Efficient Foundation Language Models." 2023. https://arxiv.org/abs/2302.13971 (SwiGLU replacing ReLU; hidden width of 2/3 of 4d)
4. Xiao, T. and Zhu, J. "Foundations of Large Language Models." 2025. https://arxiv.org/abs/2501.09223 (GELU adopted in BERT and GPT-3)

### Sources for 4.3

1. Baydin, A. G., Pearlmutter, B. A., Radul, A. A., and Siskind, J. M. "Automatic differentiation in machine learning: a survey." Journal of Machine Learning Research 18 (2018). https://arxiv.org/abs/1502.05767 (reverse mode and backpropagation history: Linnainmaa 1970, Werbos 1974, Parker 1985, Rumelhart et al. 1986)
2. Schmidhuber, J. "Deep Learning in Neural Networks: An Overview." Neural Networks 61 (2015). https://arxiv.org/abs/1404.7828 (Section 5.5 on the development of backpropagation)
3. Kaplan, J., et al. "Scaling Laws for Neural Language Models." 2020. https://arxiv.org/abs/2001.08361 (backward pass about twice the compute of the forward pass; about 6N operations per training token)
4. Rumelhart, D. E., Hinton, G. E., and Williams, R. J. "Learning representations by back-propagating errors." Nature 323, 533-536 (1986).

### Sources for 4.4

1. He, K., Zhang, X., Ren, S., and Sun, J. "Delving Deep into Rectifiers: Surpassing Human-Level Performance on ImageNet Classification." ICCV 2015. https://arxiv.org/abs/1502.01852 (He initialization; 22-layer and 30-layer comparison with Xavier; the 30-layer versus 14-layer error figures)
2. Glorot, X. and Bengio, Y. "Understanding the difficulty of training deep feedforward neural networks." AISTATS 2010. (Xavier initialization; the linear-activation assumption is described in source 1)
3. Radford, A., et al. "Language Models are Unsupervised Multitask Learners." OpenAI, 2019. (scaling residual-layer weights at initialization by 1/sqrt(N))
4. Zhang, A., Lipton, Z., Li, M., and Smola, A. "Dive into Deep Learning," parameter initialization material. https://d2l.ai/slides/pytorch/chapter_builders-guide/init.html (PyTorch default for linear layers; depth-scaled initialization; truncated normal with std 0.02 in BERT and ViT)

### Sources for 4.5

1. Ioffe, S. and Szegedy, C. "Batch Normalization: Accelerating Deep Network Training by Reducing Internal Covariate Shift." ICML 2015. https://arxiv.org/abs/1502.03167 (14 times fewer training steps; higher learning rates; 4.82 percent top-5 test error for the ensemble)
2. Santurkar, S., Tsipras, D., Ilyas, A., and Madry, A. "How Does Batch Normalization Help Optimization?" NeurIPS 2018. https://arxiv.org/abs/1805.11604 (the link to internal covariate shift is tenuous; smoother optimization landscape)
3. Xiong, R., et al. "On Layer Normalization in the Transformer Architecture." ICML 2020. https://arxiv.org/abs/2002.04745 (Post-LN gradients near the output are large at initialization; Pre-LN trains without warm-up)
4. Kim, J., et al. "Peri-LN: Revisiting Normalization Layer in the Transformer Architecture." 2025. https://arxiv.org/abs/2502.02732 (Pre-LN and Post-LN placements; LayerNorm and RMSNorm references; no consensus on the best placement)

### Sources for 4.6

1. Hinton, G. E., Srivastava, N., Krizhevsky, A., Sutskever, I., and Salakhutdinov, R. R. "Improving neural networks by preventing co-adaptation of feature detectors." 2012. https://arxiv.org/abs/1207.0580 (dropout with p = 0.5; co-adaptation; the "mean network" at test time; results on MNIST, TIMIT and CIFAR-10)
2. Krizhevsky, A., Sutskever, I., and Hinton, G. "ImageNet Classification with Deep Convolutional Neural Networks." NeurIPS 2012. https://papers.nips.cc/paper/4824-imagenet-classification-with-deep-convolutional-neural-networks (dropout on the first two fully connected layers; roughly doubles iterations to converge)
3. Liu, H., Bauer, J., and Manning, C. D. "Drop Dropout on Single-Epoch Language Model Pretraining." Findings of ACL 2025. https://arxiv.org/abs/2505.24788 (dropout rates of 0.1 in BERT, GPT-2 and T5; no reported use in LLaMA; removing dropout gave the best models in single-epoch pretraining)
4. Liu, Z., et al. "Dropout Reduces Underfitting." ICML 2023. https://arxiv.org/abs/2303.01500 (falling dropout rates as data grows; early dropout and late dropout)

### Sources for 4.7

1. PyTorch documentation, "Autograd mechanics" and "torch.autograd." https://pytorch.org/docs/stable/ (requires_grad, backward, gradient accumulation, locally disabling gradient computation)
2. "PyTorch 2.10 Release Blog." PyTorch, January 2026. https://pytorch.org/blog/pytorch-2.10-release/ (torch.compile introduced in the 2.0 series; TorchScript deprecated in favour of torch.export; release cadence of one per two months in 2026)
3. "Official PyTorch Documentary Revisits Its Past, and Its Future." The New Stack. https://thenewstack.io/official-pytorch-documentary-revisits-its-past-and-its-future/ (PyTorch released January 2017; move to its own foundation in 2022); see also "Why PyTorch gets all the love," The New Stack (dynamic graphs and Chainer's define-by-run)
4. "Chainer." Wikipedia. https://en.wikipedia.org/wiki/Chainer (first release June 2015; define-by-run versus the define-and-run approach of Theano and TensorFlow)

### Sources for 4.8

1. LeCun, Y., Boser, B., Denker, J. S., Henderson, D., Howard, R. E., Hubbard, W., and Jackel, L. D. "Backpropagation Applied to Handwritten Zip Code Recognition." Neural Computation 1(4), 541-551 (1989).
2. LeCun, Y., Bottou, L., Bengio, Y., and Haffner, P. "Gradient-Based Learning Applied to Document Recognition." Proceedings of the IEEE 86(11), 2278-2324 (1998). (LeNet-5; the check-reading system deployed in NCR's check-recognition systems)
3. He, K., Zhang, X., Ren, S., and Sun, J. "Deep Residual Learning for Image Recognition." CVPR 2016. https://arxiv.org/abs/1512.03385 (the degradation problem; residual connections; 152 layers; 3.57 percent top-5 error; ILSVRC 2015)
4. Krizhevsky, A., Sutskever, I., and Hinton, G. "ImageNet Classification with Deep Convolutional Neural Networks." NeurIPS 2012. (see the sources for 4.2: 15.3 percent versus 26.2 percent top-5 error)

### Sources for 4.9

1. Hochreiter, S. and Schmidhuber, J. "Long Short-Term Memory." Neural Computation 9(8), 1735-1780 (1997). (the LSTM and the constant error carousel)
2. Chung, J., Gulcehre, C., Cho, K., and Bengio, Y. "Empirical Evaluation of Gated Recurrent Neural Networks on Sequence Modeling." 2014. https://arxiv.org/abs/1412.3555 (LSTM and GRU definitions; forget and input gates; GRU from Cho et al. 2014)
3. Jozefowicz, R., Zaremba, W., and Sutskever, I. "An Empirical Exploration of Recurrent Network Architectures." ICML 2015. https://proceedings.mlr.press/v37/jozefowicz15.pdf (over ten thousand architectures; forget-gate bias of 1 closes the gap between LSTM and GRU)
4. Beaufays, F. "The neural networks behind Google Voice transcription." Google Research Blog, 11 August 2015. https://research.google/blog/the-neural-networks-behind-google-voice-transcription/ (LSTM rebuild of Voice transcription; error rate roughly halved against the older GMM-based system)

### Sources for 4.10

1. Sutskever, I., Vinyals, O., and Le, Q. V. "Sequence to Sequence Learning with Neural Networks." NeurIPS 2014. https://arxiv.org/abs/1409.3215 (four-layer LSTMs; source reversal 26.17 to 30.59 BLEU; ensemble 34.81 versus 33.30 for the phrase-based baseline; reranking 36.5 versus 37.0)
2. Cho, K., et al. "Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation." EMNLP 2014. https://arxiv.org/abs/1406.1078 (the RNN encoder-decoder used to score phrase pairs)
3. Bahdanau, D., Cho, K., and Bengio, Y. "Neural Machine Translation by Jointly Learning to Align and Translate." 2014. https://arxiv.org/abs/1409.0473 (attention as the answer to the fixed-vector bottleneck)
4. Wu, Y., et al. "Google's Neural Machine Translation System: Bridging the Gap between Human and Machine Translation." 2016. https://arxiv.org/abs/1609.08144 (8 encoder and 8 decoder LSTM layers; residual and attention connections; wordpieces; 60 percent fewer translation errors in human side-by-side evaluation; BLEU optimization not reflected in human evaluation)

### Sources for 4.11

1. Mikolov, T., Chen, K., Corrado, G., and Dean, J. "Efficient Estimation of Word Representations in Vector Space." 2013. https://arxiv.org/abs/1301.3781 (CBOW and skip-gram; the king, man, woman, queen vector arithmetic, credited there to Mikolov, Yih and Zweig, NAACL 2013)
2. Mikolov, T., Sutskever, I., Chen, K., Corrado, G., and Dean, J. "Distributed Representations of Words and Phrases and their Compositionality." NeurIPS 2013. https://arxiv.org/abs/1310.4546 (negative sampling; subsampling of frequent words; more than 100 billion words per day; indifference to word order and idiomatic phrases)
3. Pennington, J., Socher, R., and Manning, C. D. "GloVe: Global Vectors for Word Representation." EMNLP 2014. https://nlp.stanford.edu/pubs/glove.pdf (weighted least squares on global co-occurrence counts, compared with skip-gram's local windows)
4. Bolukbasi, T., Chang, K.-W., Zou, J., Saligrama, V., and Kalai, A. "Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings." NeurIPS 2016. https://arxiv.org/abs/1607.06520 (gender stereotypes in Google News embeddings; the debiasing algorithm)

Verified on: 2026-12-08
